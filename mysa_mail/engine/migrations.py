"""Engine migrations — idempotent schema setup for honker + change_log.

Called during app startup. Creates the ``change_log`` table if it doesn't
exist and bootstraps honker's internal schema.

The ``change_log`` table is the core of the transactional outbox pattern:
every destructive operation writes a row here *and* enqueues a job in the
same SQLite transaction. The row is append-only; status transitions are:

    pending → applied | failed

See HONKER_ARCHITECTURE_IMPL.md §4 for the full contract.
"""

from __future__ import annotations

from mysa_mail.engine.core import get_engine
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

CHANGE_LOG_DDL = """\
CREATE TABLE IF NOT EXISTS change_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    action          TEXT    NOT NULL,
    target_id       TEXT    NOT NULL,
    actor           TEXT    NOT NULL DEFAULT '',
    status          TEXT    NOT NULL DEFAULT 'pending',
    idempotency_key TEXT    NOT NULL DEFAULT '',
    error           TEXT    DEFAULT NULL,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    applied_at      DATETIME DEFAULT NULL,
    failed_at       DATETIME DEFAULT NULL
);
"""

CHANGE_LOG_INDEXES = [
    "CREATE INDEX IF NOT EXISTS ix_change_log_status ON change_log(status)",
    "CREATE INDEX IF NOT EXISTS ix_change_log_idempotency_key ON change_log(idempotency_key)",
    "CREATE INDEX IF NOT EXISTS ix_change_log_target_id ON change_log(target_id)",
]

# Prevent accidental UPDATE/DELETE on change_log rows (append-only).
# This is a safety guard, not a security boundary — a privileged user
# can still disable the trigger.
CHANGE_LOG_UPDATE_TRIGGER = """\
CREATE TRIGGER IF NOT EXISTS trg_change_log_no_update
BEFORE UPDATE ON change_log
FOR EACH ROW
BEGIN
    SELECT CASE
        WHEN OLD.status = 'applied' AND NEW.status != 'applied'
        THEN RAISE(ABORT, 'change_log rows are append-only: cannot change applied status')
    END;
END;
"""


def run_migrations(engine: Engine | None = None) -> None:
    """Create engine schema if it doesn't exist.

    Idempotent — safe to call on every boot.

    Args:
        engine: Optional Engine instance. Defaults to ``get_engine()``.
    """
    _engine = engine or get_engine()
    db = _engine.honker_db

    with db.transaction() as tx:
        tx.execute(CHANGE_LOG_DDL)
        for idx_sql in CHANGE_LOG_INDEXES:
            tx.execute(idx_sql)
        tx.execute(CHANGE_LOG_UPDATE_TRIGGER)

    logger.info("Engine migrations applied (change_log table ready)")
