"""Bridge between honker notifications and WebSocket fan-out.

When the transactional outbox writes a change (move, delete, categorize),
it also calls ``tx.notify(channel, payload)``. This module provides a
listener that consumes those notifications and broadcasts them to
connected WebSocket clients.

The listener runs as a background asyncio task started by the engine
lifespan. It uses honker's ``db.listen()`` API to subscribe to channels
and converts each notification into a ``WSMessage`` broadcast.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from mysa_mail.api.websocket import (
    WSEventType,
    WSMessage,
    manager,
)
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

# Maps notification channel names to WS event types.
_CHANNEL_MAP: dict[str, WSEventType] = {
    "inbox-changed": WSEventType.EMAIL_MOVED,
    "email-deleted": WSEventType.EMAIL_DELETED,
    "email-categorized": WSEventType.EMAIL_FLAGGED,
    "email-moved": WSEventType.EMAIL_MOVED,
    "sync-progress": WSEventType.SYNC_PROGRESS,
}


def _notify_to_ws_message(channel: str, payload: dict[str, Any]) -> WSMessage:
    """Convert a honker notification to a WebSocket message."""
    event_type = _CHANNEL_MAP.get(channel, WSEventType.EMAIL_MOVED)
    return WSMessage(
        type=event_type,
        data=payload,
    )


async def start_notification_listener(engine: Any) -> asyncio.Task:
    """Start a background task that listens for honker notifications.

    Uses ``db.listen()`` which blocks until the stop event is set.
    Each notification is converted to a WSMessage and broadcast to
    all connected WebSocket clients.

    Returns:
        The asyncio task running the listener.
    """
    db = engine.honker_db
    stop_event = asyncio.Event()

    async def _listener():
        logger.info("Honker notification listener started")
        try:
            async for channel, payload_bytes in db.listen():
                if stop_event.is_set():
                    break
                try:
                    payload = json.loads(payload_bytes) if isinstance(payload_bytes, str) else payload_bytes
                    if not isinstance(payload, dict):
                        payload = {"raw": payload}
                    msg = _notify_to_ws_message(channel, payload)
                    await manager.broadcast(msg)
                    logger.debug(
                        "Notification → WS broadcast",
                        channel=channel,
                        ws_type=msg.type,
                    )
                except Exception:
                    logger.exception("Failed to process notification", channel=channel)
        except Exception:
            logger.exception("Notification listener crashed")
        finally:
            logger.info("Honker notification listener stopped")

    task = asyncio.create_task(_listener())
    # Store stop_event on the task for graceful shutdown
    task._stop_event = stop_event  # type: ignore[attr-defined]
    return task


def stop_notification_listener(task: asyncio.Task) -> None:
    """Signal a notification listener task to stop."""
    stop_event = getattr(task, "_stop_event", None)
    if stop_event:
        stop_event.set()
