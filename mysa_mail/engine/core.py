"""Engine core — singleton honker.Database wrapper owned by FastAPI lifespan.

This is the single entry point for all honker operations. The Engine opens
the same .db file that SQLAlchemy uses, so transactional outbox semantics
(business write + queue enqueue in the same SQLite tx) work natively.

Usage in lifespan::

    from mysa_mail.engine import get_engine, Engine

    engine = Engine(get_settings().database_url)
    register_schedules(engine)
    register_graph_tasks(engine)
    engine.start_workers()  # background asyncio task
    # ... app runs ...
    engine.stop_workers()
    engine.close()

Or lazily::

    engine = get_engine()  # creates on first call
"""

from __future__ import annotations

import asyncio
import pathlib
from typing import TYPE_CHECKING

import honker

from mysa_mail.engine.alpha_risk import HONKER_EXTENSION_LOAD_RISK_ACCEPTED
from mysa_mail.utils.logging import get_logger

if TYPE_CHECKING:
    from honker import Database as HonkerDatabase

logger = get_logger(__name__)


def _sqlite_path_from_url(database_url: str) -> str:
    """Extract the filesystem path from a SQLAlchemy sqlite URL.

    ``sqlite+aiosqlite:///./mysa_mail.db`` → ``./mysa_mail.db``
    """
    # Strip the scheme prefix (e.g. "sqlite+aiosqlite:///" or "sqlite:///")
    if ":///" in database_url:
        path = database_url.split(":///", 1)[1]
    elif "://" in database_url:
        path = database_url.split("://", 1)[1]
    else:
        path = database_url
    return path


class Engine:
    """Honker engine — owns the Database singleton and typed queue registry.

    Attributes:
        graph_ops: Queue for Microsoft Graph mutating operations.
        gmail_ops: Queue for Gmail mutating operations (future).
        apple_ops: Queue for Apple Mail operations (future).
        unsubscribes: Queue for List-Unsubscribe HTTP/mailto calls.
    """

    def __init__(self, database_url: str) -> None:
        assert HONKER_EXTENSION_LOAD_RISK_ACCEPTED, (
            "Honker extension load risk not accepted. "
            "See mysa_mail/engine/alpha_risk.py"
        )
        db_path = _sqlite_path_from_url(database_url)
        # Ensure parent directory exists
        pathlib.Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self._db: HonkerDatabase = honker.open(db_path)
        self.graph_ops = self._db.queue("graph-ops")
        self.gmail_ops = self._db.queue("gmail-ops")
        self.apple_ops = self._db.queue("apple-ops")
        self.unsubscribes = self._db.queue("unsubscribes")

        logger.info(
            "Engine initialized",
            db_path=db_path,
            queues=["graph-ops", "gmail-ops", "apple-ops", "unsubscribes"],
        )

    @property
    def honker_db(self) -> HonkerDatabase:
        """Escape hatch — prefer the typed queues above."""
        return self._db

    def start_workers(self, concurrency: int = 4) -> None:
        """Start honker's background workers and notification listener.

        This must be called AFTER task handlers are registered
        (via ``register_graph_tasks()`` etc.). The workers claim
        jobs from the queues and dispatch them to the registered
        task handlers. The notification listener bridges honker
        notifications to WebSocket fan-out.

        Args:
            concurrency: Number of concurrent worker coroutines per queue.
        """
        self._stop_event = asyncio.Event()
        self._worker_task = asyncio.ensure_future(
            self._db.run_workers(
                concurrency=concurrency,
                stop_event=self._stop_event,
            )
        )

        # Start notification listener for WS fan-out
        from mysa_mail.engine.notify_ws import start_notification_listener
        self._notify_task = asyncio.ensure_future(
            start_notification_listener(self)
        )

        logger.info("Honker workers + notification listener started", concurrency=concurrency)

    def stop_workers(self) -> None:
        """Signal workers and listener to stop."""
        if hasattr(self, "_stop_event") and self._stop_event:
            self._stop_event.set()
            logger.info("Honker workers stopping")
        if hasattr(self, "_notify_task") and self._notify_task:
            from mysa_mail.engine.notify_ws import stop_notification_listener
            stop_notification_listener(self._notify_task)
            logger.info("Notification listener stopping")
        # The worker task will be cleaned up when the event loop shuts down

    def close(self) -> None:
        """Stop workers and close the honker database connection."""
        self.stop_workers()
        self._db.close()
        logger.info("Engine closed")


_engine: Engine | None = None


def get_engine() -> Engine:
    """Get or create the singleton Engine instance.

    Uses the database URL from application settings.
    """
    global _engine
    if _engine is None:
        from mysa_mail.config import get_settings

        settings = get_settings()
        _engine = Engine(settings.database_url)
    return _engine


def reset_engine() -> None:
    """Reset the singleton — used in tests only."""
    global _engine
    if _engine is not None:
        _engine.close()
    _engine = None
