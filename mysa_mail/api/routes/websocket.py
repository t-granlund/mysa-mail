"""WebSocket API routes."""

from typing import Any

from fastapi import APIRouter, Query, WebSocket

from mysa_mail.api.websocket import (
    WSEventType,
    manager,
    websocket_endpoint,
)
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/ws", tags=["WebSocket"])


@router.websocket("")
async def ws_connect(
    websocket: WebSocket,
    user_id: str = Query(..., description="User ID for the connection"),
) -> None:
    """
    WebSocket endpoint for real-time updates.

    Connect with: ws://localhost:8001/api/v1/ws?user_id=your-user-id

    Message format (send):
    ```json
    {"type": "ping"}
    ```

    Message format (receive):
    ```json
    {
        "id": "uuid",
        "type": "email.new",
        "timestamp": "2025-01-17T...",
        "account_id": "account-123",
        "data": {...}
    }
    ```

    Event types:
    - connected, disconnected, ping, pong
    - email.new, email.read, email.unread, email.deleted, email.moved
    - calendar.event.new, calendar.event.updated, calendar.event.deleted
    - sync.started, sync.progress, sync.completed, sync.error
    """
    await websocket_endpoint(websocket, user_id)


@router.get("/status")
async def ws_status() -> dict[str, Any]:
    """
    Get WebSocket connection status.

    Returns connection counts and connected users.
    """
    return {
        "total_connections": manager.get_connection_count(),
        "connected_users": len(manager.get_connected_users()),
        "users": manager.get_connected_users(),
    }


@router.get("/events")
async def list_event_types() -> dict[str, Any]:
    """
    List all available WebSocket event types.
    """
    return {
        "event_types": [e.value for e in WSEventType],
        "categories": {
            "connection": ["connected", "disconnected", "ping", "pong", "error"],
            "email": [
                "email.new",
                "email.read",
                "email.unread",
                "email.deleted",
                "email.moved",
                "email.flagged",
            ],
            "calendar": [
                "calendar.event.new",
                "calendar.event.updated",
                "calendar.event.deleted",
                "calendar.reminder",
            ],
            "sync": ["sync.started", "sync.progress", "sync.completed", "sync.error"],
            "account": ["account.connected", "account.disconnected", "account.error"],
        },
    }
