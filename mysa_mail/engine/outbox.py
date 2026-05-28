"""Transactional outbox — the core safety primitive.

Every destructive Graph/GMail/Apple operation MUST go through
``transactional_change(...)``. This guarantees:

1. A ``change_log`` row is written (the audit trail).
2. The side-effect job is enqueued (the deferred work).
3. Both commit together — or neither does.

Enforced by fitness function: ``test_graph_destructive_calls_only_in_engine_jobs``.

See HONKER_ARCHITECTURE_IMPL.md §4 for the full contract.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from mysa_mail.engine.core import get_engine
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


@contextmanager
def transactional_change(
    *,
    action: str,
    target_id: str,
    actor: str,
    engine: Engine | None = None,
) -> Generator[tuple, None, None]:
    """Open one honker transaction for a destructive mail operation.

    Use the yielded ``(tx, change_log_id)`` to:
      1. enqueue the side-effect job with ``queue.enqueue(..., tx=tx)``
      2. optionally write additional audit data

    Both the change_log INSERT and the queue enqueue commit together.

    Args:
        action: What operation (e.g. ``"graph.move"``, ``"unsubscribe"``).
        target_id: The ID of the target entity (message ID, sender, etc.).
        actor: Who initiated the action (user ID, system, rule ID).
        engine: Optional Engine instance. Defaults to ``get_engine()``.

    Yields:
        Tuple of ``(honker_transaction, change_log_id)``.

    Example::

        with transactional_change(
            action="graph.move", target_id=msg_id, actor="user-42"
        ) as (tx, cl_id):
            engine.graph_ops.enqueue({
                "op": "move",
                "message_id": msg_id,
                "destination_folder_id": folder_id,
                "idempotency_key": f"move-{msg_id}-{folder_id}",
                "change_log_id": cl_id,
            }, tx=tx)
    """
    _engine = engine or get_engine()
    db = _engine.honker_db
    with db.transaction() as tx:
        # Create the change_log row (append-only audit)
        tx.execute(
            """\
            INSERT INTO change_log
                (action, target_id, actor, status, idempotency_key)
            VALUES (?, ?, ?, 'pending', '')
            """,
            [action, target_id, actor],
        )
        row = tx.query("SELECT last_insert_rowid() as id")
        cl_id: int = row[0]["id"]

        yield tx, cl_id

        # The caller has done their enqueue(..., tx=tx) by now.
        # When the ``with`` block exits normally, the transaction commits.
        # If an exception is raised, the transaction rolls back —
        # both the change_log row AND the queue row disappear.

    logger.debug(
        "Transactional change committed",
        action=action,
        target_id=target_id,
        change_log_id=cl_id,
    )


async def mark_change_applied(change_log_id: int) -> None:
    """Transition a change_log row from ``pending`` to ``applied``.

    Called by job handlers after the side-effect succeeds.
    Must not be called inside a honker transaction — this uses its
    own SQLAlchemy session.
    """
    from mysa_mail.storage.database import get_session
    from sqlalchemy import text

    async with get_session() as session:
        await session.execute(
            text(
                "UPDATE change_log SET status = 'applied', applied_at = CURRENT_TIMESTAMP "
                "WHERE id = :id AND status = 'pending'"
            ),
            {"id": change_log_id},
        )


async def mark_change_failed(change_log_id: int, error: str) -> None:
    """Transition a change_log row from ``pending`` to ``failed``.

    Called by job handlers when the side-effect permanently fails.
    """
    from mysa_mail.storage.database import get_session
    from sqlalchemy import text

    async with get_session() as session:
        await session.execute(
            text(
                "UPDATE change_log SET status = 'failed', error = :error, failed_at = CURRENT_TIMESTAMP "
                "WHERE id = :id AND status = 'pending'"
            ),
            {"id": change_log_id, "error": error},
        )
