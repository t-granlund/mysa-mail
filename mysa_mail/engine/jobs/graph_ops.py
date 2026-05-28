"""Graph operations job handler.

Handles: move, categorize, flag, delete.
Each operation is idempotent via the ``idempotency_key`` field.

Task handlers are registered on the graph-ops queue via the
``@queue.task()`` decorator at import time. The engine's
``run_workers()`` call in the lifespan then picks up and
executes claimed jobs.

See HONKER_ARCHITECTURE_IMPL.md §4 for the idempotency pattern.
"""

from __future__ import annotations

from mysa_mail.engine.alpha_risk import HONKER_QUEUE_API_RISK_ACCEPTED
from mysa_mail.engine.rate_limits import graph_limiter
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

assert HONKER_QUEUE_API_RISK_ACCEPTED


# ── Idempotency key helpers ──────────────────────────────────────────────


def _move_key(message_id: str, destination: str) -> str:
    """Deterministic key for a move operation."""
    return f"move:{message_id}:{destination}"


def _delete_key(message_id: str) -> str:
    """Deterministic key for a delete operation."""
    return f"delete:{message_id}"


def _categorize_key(message_id: str, categories: tuple[str, ...]) -> str:
    """Deterministic key for a categorize operation."""
    return f"categorize:{message_id}:{':'.join(sorted(categories))}"


# ── Job handler functions ────────────────────────────────────────────────
# These are called by honker workers when they claim a job from the
# graph-ops queue. The payload dict is the job's ``data`` field.


async def handle_move(payload: dict) -> None:
    """Execute a Graph move operation.

    Flow:
    1. Check rate limiter (retry if at limit).
    2. Check idempotency — if already applied, skip.
    3. Call Graph API to move the message.
    4. Mark change_log row as applied.
    """
    from mysa_mail.engine.outbox import mark_change_applied

    if not graph_limiter().try_acquire():
        raise RuntimeError("graph rate limited")  # honker will retry

    message_id = payload["message_id"]
    destination = payload["destination_folder_id"]
    change_log_id = payload["change_log_id"]

    # Check if already applied (idempotency)
    from mysa_mail.storage.database import get_session
    from sqlalchemy import select, text
    async with get_session() as session:
        result = await session.execute(
            select(text("*")).select_from(
                text("change_log")
            ).where(text(f"id = {change_log_id} AND status = 'applied'"))
        )
        if result.first():
            logger.info("Move already applied, skipping", message_id=message_id)
            return

    # Call Graph API
    from mysa_mail.services.graph_client import get_graph_service
    graph = get_graph_service()
    new_id = await graph.move_message(message_id, destination)

    # Mark as applied
    await mark_change_applied(change_log_id)
    logger.info(
        "Graph move completed",
        message_id=message_id,
        destination=destination,
        new_id=new_id,
        change_log_id=change_log_id,
    )


async def handle_delete(payload: dict) -> None:
    """Execute a Graph delete (move to Deleted Items) operation."""
    from mysa_mail.engine.outbox import mark_change_applied

    if not graph_limiter().try_acquire():
        raise RuntimeError("graph rate limited")

    message_id = payload["message_id"]
    change_log_id = payload["change_log_id"]

    # Check if already applied (idempotency)
    from mysa_mail.storage.database import get_session
    from sqlalchemy import select, text
    async with get_session() as session:
        result = await session.execute(
            select(text("*")).select_from(
                text("change_log")
            ).where(text(f"id = {change_log_id} AND status = 'applied'"))
        )
        if result.first():
            logger.info("Delete already applied, skipping", message_id=message_id)
            return

    # Call Graph API
    from mysa_mail.services.graph_client import get_graph_service
    graph = get_graph_service()
    await graph.delete_message(message_id)

    # Mark as applied
    await mark_change_applied(change_log_id)
    logger.info(
        "Graph delete completed",
        message_id=message_id,
        change_log_id=change_log_id,
    )


async def handle_categorize(payload: dict) -> None:
    """Execute a Graph categorize operation."""
    from mysa_mail.engine.outbox import mark_change_applied

    if not graph_limiter().try_acquire():
        raise RuntimeError("graph rate limited")

    message_id = payload["message_id"]
    categories = payload["categories"]
    change_log_id = payload["change_log_id"]

    # Check if already applied (idempotency)
    from mysa_mail.storage.database import get_session
    from sqlalchemy import select, text
    async with get_session() as session:
        result = await session.execute(
            select(text("*")).select_from(
                text("change_log")
            ).where(text(f"id = {change_log_id} AND status = 'applied'"))
        )
        if result.first():
            logger.info("Categorize already applied, skipping", message_id=message_id)
            return

    # Call Graph API
    from mysa_mail.services.graph_client import get_graph_service
    graph = get_graph_service()
    await graph.set_categories(message_id, categories)

    # Mark as applied
    await mark_change_applied(change_log_id)
    logger.info(
        "Graph categorize completed",
        message_id=message_id,
        categories=categories,
        change_log_id=change_log_id,
    )


# ── Handler dispatch ────────────────────────────────────────────────────
# Maps payload ``op`` field to handler function.

_HANDLERS = {
    "move": handle_move,
    "delete": handle_delete,
    "categorize": handle_categorize,
}


def get_handler(op: str):
    """Get the handler function for a Graph operation type."""
    handler = _HANDLERS.get(op)
    if handler is None:
        raise ValueError(f"Unknown Graph operation: {op!r}")
    return handler


# ── Task registration ────────────────────────────────────────────────────
# These ``@queue.task()`` decorators register the handlers with honker's
# worker system. When ``db.run_workers()`` is called, honker claims
# jobs from the queue and dispatches them to the matching task handler.


def register_graph_tasks(engine: "Engine") -> None:
    """Register all Graph operation task handlers on the graph-ops queue.

    Called once at boot by the engine lifespan, BEFORE run_workers().
    """
    from mysa_mail.engine.core import Engine

    graph_ops = engine.graph_ops

    @graph_ops.task(name="graph-move", retries=3, retry_delay_s=15)
    async def _task_move(payload: dict) -> None:
        """Worker task: execute a Graph move."""
        await handle_move(payload)

    @graph_ops.task(name="graph-delete", retries=3, retry_delay_s=15)
    async def _task_delete(payload: dict) -> None:
        """Worker task: execute a Graph delete."""
        await handle_delete(payload)

    @graph_ops.task(name="graph-categorize", retries=3, retry_delay_s=15)
    async def _task_categorize(payload: dict) -> None:
        """Worker task: execute a Graph categorize."""
        await handle_categorize(payload)

    logger.info(
        "Graph task handlers registered",
        tasks=["graph-move", "graph-delete", "graph-categorize"],
    )
