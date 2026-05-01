"""WebSocket support for real-time updates.

Provides:
- Live email notifications (new, read, deleted)
- Calendar event updates
- Sync status updates
- Connection management with reconnection support
"""

import asyncio
import json
from datetime import datetime, UTC
from enum import StrEnum
from typing import Any
from uuid import uuid4

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class WSEventType(StrEnum):
    """WebSocket event types."""
    
    # Connection events
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    PING = "ping"
    PONG = "pong"
    ERROR = "error"
    
    # Email events
    EMAIL_NEW = "email.new"
    EMAIL_READ = "email.read"
    EMAIL_UNREAD = "email.unread"
    EMAIL_DELETED = "email.deleted"
    EMAIL_MOVED = "email.moved"
    EMAIL_FLAGGED = "email.flagged"
    
    # Calendar events
    CALENDAR_EVENT_NEW = "calendar.event.new"
    CALENDAR_EVENT_UPDATED = "calendar.event.updated"
    CALENDAR_EVENT_DELETED = "calendar.event.deleted"
    CALENDAR_REMINDER = "calendar.reminder"
    
    # Sync events
    SYNC_STARTED = "sync.started"
    SYNC_PROGRESS = "sync.progress"
    SYNC_COMPLETED = "sync.completed"
    SYNC_ERROR = "sync.error"
    
    # Account events
    ACCOUNT_CONNECTED = "account.connected"
    ACCOUNT_DISCONNECTED = "account.disconnected"
    ACCOUNT_ERROR = "account.error"


class WSMessage(BaseModel):
    """WebSocket message format."""
    
    id: str = Field(default_factory=lambda: str(uuid4()))
    type: WSEventType
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    account_id: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)
    
    def to_json(self) -> str:
        """Serialize to JSON string."""
        return self.model_dump_json()


class ConnectionManager:
    """
    Manages WebSocket connections.
    
    Features:
    - Multiple connections per user
    - Connection health monitoring
    - Automatic cleanup of dead connections
    - Broadcast to all user connections
    """
    
    def __init__(self):
        # user_id -> list of (connection_id, websocket)
        self._connections: dict[str, list[tuple[str, WebSocket]]] = {}
        self._connection_metadata: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()
    
    async def connect(
        self,
        websocket: WebSocket,
        user_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """
        Accept a new WebSocket connection.
        
        Args:
            websocket: The WebSocket instance
            user_id: User identifier
            metadata: Optional connection metadata
        
        Returns:
            Connection ID
        """
        await websocket.accept()
        connection_id = str(uuid4())
        
        async with self._lock:
            if user_id not in self._connections:
                self._connections[user_id] = []
            
            self._connections[user_id].append((connection_id, websocket))
            self._connection_metadata[connection_id] = {
                "user_id": user_id,
                "connected_at": datetime.now(UTC),
                "last_ping": datetime.now(UTC),
                **(metadata or {}),
            }
        
        logger.info(
            "WebSocket connected",
            user_id=user_id,
            connection_id=connection_id,
            total_connections=len(self._connections.get(user_id, [])),
        )
        
        # Send connection confirmation
        await self.send_to_connection(
            connection_id,
            WSMessage(
                type=WSEventType.CONNECTED,
                data={"connection_id": connection_id},
            ),
        )
        
        return connection_id
    
    async def disconnect(self, connection_id: str) -> None:
        """Remove a WebSocket connection."""
        async with self._lock:
            metadata = self._connection_metadata.pop(connection_id, None)
            if not metadata:
                return
            
            user_id = metadata["user_id"]
            if user_id in self._connections:
                self._connections[user_id] = [
                    (cid, ws) for cid, ws in self._connections[user_id]
                    if cid != connection_id
                ]
                if not self._connections[user_id]:
                    del self._connections[user_id]
        
        logger.info(
            "WebSocket disconnected",
            connection_id=connection_id,
            user_id=metadata.get("user_id") if metadata else None,
        )
    
    async def send_to_connection(
        self,
        connection_id: str,
        message: WSMessage,
    ) -> bool:
        """Send a message to a specific connection."""
        async with self._lock:
            for user_id, connections in self._connections.items():
                for cid, websocket in connections:
                    if cid == connection_id:
                        try:
                            await websocket.send_text(message.to_json())
                            return True
                        except Exception as e:
                            logger.error(
                                "Failed to send to connection",
                                connection_id=connection_id,
                                error=str(e),
                            )
                            return False
        return False
    
    async def send_to_user(
        self,
        user_id: str,
        message: WSMessage,
    ) -> int:
        """
        Send a message to all connections for a user.
        
        Returns:
            Number of connections that received the message
        """
        sent_count = 0
        dead_connections: list[str] = []
        
        async with self._lock:
            connections = self._connections.get(user_id, [])
            
            for connection_id, websocket in connections:
                try:
                    await websocket.send_text(message.to_json())
                    sent_count += 1
                except Exception as e:
                    logger.warning(
                        "Connection dead, marking for removal",
                        connection_id=connection_id,
                        error=str(e),
                    )
                    dead_connections.append(connection_id)
        
        # Clean up dead connections
        for connection_id in dead_connections:
            await self.disconnect(connection_id)
        
        return sent_count
    
    async def broadcast(
        self,
        message: WSMessage,
        exclude_user: str | None = None,
    ) -> int:
        """
        Broadcast a message to all connected users.
        
        Args:
            message: Message to broadcast
            exclude_user: Optional user to exclude
        
        Returns:
            Number of users that received the message
        """
        sent_count = 0
        
        async with self._lock:
            user_ids = list(self._connections.keys())
        
        for user_id in user_ids:
            if user_id != exclude_user:
                count = await self.send_to_user(user_id, message)
                if count > 0:
                    sent_count += 1
        
        return sent_count
    
    async def handle_ping(self, connection_id: str) -> None:
        """Handle ping from client, update last_ping time."""
        async with self._lock:
            if connection_id in self._connection_metadata:
                self._connection_metadata[connection_id]["last_ping"] = datetime.now(UTC)
        
        await self.send_to_connection(
            connection_id,
            WSMessage(type=WSEventType.PONG),
        )
    
    def get_connection_count(self, user_id: str | None = None) -> int:
        """Get number of active connections."""
        if user_id:
            return len(self._connections.get(user_id, []))
        return sum(len(conns) for conns in self._connections.values())
    
    def get_connected_users(self) -> list[str]:
        """Get list of connected user IDs."""
        return list(self._connections.keys())


# Global connection manager instance
manager = ConnectionManager()


async def websocket_endpoint(websocket: WebSocket, user_id: str):
    """
    Main WebSocket endpoint handler.
    
    Handles:
    - Connection lifecycle
    - Ping/pong for keepalive
    - Client messages
    """
    connection_id = await manager.connect(websocket, user_id)
    
    try:
        while True:
            try:
                # Wait for message with timeout for keepalive
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=60.0,  # 60 second timeout
                )
                
                try:
                    message = json.loads(data)
                    msg_type = message.get("type", "")
                    
                    if msg_type == "ping":
                        await manager.handle_ping(connection_id)
                    else:
                        # Handle other client messages
                        logger.debug(
                            "Received WebSocket message",
                            connection_id=connection_id,
                            type=msg_type,
                        )
                
                except json.JSONDecodeError:
                    logger.warning(
                        "Invalid JSON in WebSocket message",
                        connection_id=connection_id,
                    )
            
            except asyncio.TimeoutError:
                # Send ping to check if connection is alive
                try:
                    await manager.send_to_connection(
                        connection_id,
                        WSMessage(type=WSEventType.PING),
                    )
                except Exception:
                    break
    
    except WebSocketDisconnect:
        logger.debug("WebSocket client disconnected", connection_id=connection_id)
    except Exception as e:
        logger.error(
            "WebSocket error",
            connection_id=connection_id,
            error=str(e),
        )
    finally:
        await manager.disconnect(connection_id)


# Helper functions for sending events
async def notify_new_email(
    user_id: str,
    account_id: str,
    message_id: str,
    subject: str,
    sender: str,
    preview: str | None = None,
) -> None:
    """Notify user of a new email."""
    await manager.send_to_user(
        user_id,
        WSMessage(
            type=WSEventType.EMAIL_NEW,
            account_id=account_id,
            data={
                "message_id": message_id,
                "subject": subject,
                "sender": sender,
                "preview": preview,
            },
        ),
    )


async def notify_email_read(
    user_id: str,
    account_id: str,
    message_id: str,
) -> None:
    """Notify user that an email was marked as read."""
    await manager.send_to_user(
        user_id,
        WSMessage(
            type=WSEventType.EMAIL_READ,
            account_id=account_id,
            data={"message_id": message_id},
        ),
    )


async def notify_calendar_event(
    user_id: str,
    account_id: str,
    event_type: WSEventType,
    event_data: dict[str, Any],
) -> None:
    """Notify user of a calendar event change."""
    await manager.send_to_user(
        user_id,
        WSMessage(
            type=event_type,
            account_id=account_id,
            data=event_data,
        ),
    )


async def notify_sync_progress(
    user_id: str,
    account_id: str,
    progress: float,
    message: str,
) -> None:
    """Notify user of sync progress."""
    await manager.send_to_user(
        user_id,
        WSMessage(
            type=WSEventType.SYNC_PROGRESS,
            account_id=account_id,
            data={
                "progress": progress,
                "message": message,
            },
        ),
    )
