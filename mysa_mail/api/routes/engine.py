"""Engine operations API routes.

Provides visibility into the honker engine: queue depths, schedule
status, change_log pending/failed counts, and failed job inspection.

All endpoints are read-only and unauthenticated (they're behind the
global auth middleware in production).
"""

from __future__ import annotations

from fastapi import APIRouter

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/engine", tags=["Engine"])


def _get_engine():
    """Get the engine singleton, or None if not initialized."""
    try:
        from mysa_mail.engine.core import get_engine
        return get_engine()
    except Exception:
        return None


@router.get("/status")
async def engine_status() -> dict:
    """Get the current engine status and queue depths.

    Returns:
        Engine status with queue depths, schedule counts,
        change_log pending/failed counts.
    """
    engine = _get_engine()
    if engine is None:
        return {"status": "not_initialized"}

    db = engine.honker_db

    # Queue depths
    queues = {}
    for q_name in ["graph-ops", "gmail-ops", "apple-ops", "unsubscribes"]:
        live = db.query(
            "SELECT COUNT(*) as cnt FROM _honker_live WHERE queue = ?", [q_name]
        )
        dead = db.query(
            "SELECT COUNT(*) as cnt FROM _honker_dead WHERE queue = ?", [q_name]
        )
        queues[q_name] = {
            "live": live[0]["cnt"],
            "dead": dead[0]["cnt"],
        }

    # Schedule status
    schedules = db.query(
        "SELECT name, cron_expr, enabled, next_fire_at FROM _honker_scheduler_tasks ORDER BY name"
    )

    # Change log status
    cl_pending = db.query("SELECT COUNT(*) as cnt FROM change_log WHERE status = 'pending'")
    cl_applied = db.query("SELECT COUNT(*) as cnt FROM change_log WHERE status = 'applied'")
    cl_failed = db.query("SELECT COUNT(*) as cnt FROM change_log WHERE status = 'failed'")

    # Rate limit bucket status
    rl_buckets = db.query(
        "SELECT key, tokens, window_s, last_refill FROM _honker_rate_limits ORDER BY key"
    )

    return {
        "status": "running",
        "queues": queues,
        "schedules": [
            {
                "name": s["name"],
                "cron": s["cron_expr"],
                "enabled": bool(s["enabled"]),
                "next_fire_at": s["next_fire_at"],
            }
            for s in schedules
        ],
        "change_log": {
            "pending": cl_pending[0]["cnt"],
            "applied": cl_applied[0]["cnt"],
            "failed": cl_failed[0]["cnt"],
        },
        "rate_limits": [
            {
                "key": r["key"],
                "tokens": r["tokens"],
                "window_s": r["window_s"],
            }
            for r in rl_buckets
        ],
    }


@router.get("/failed")
async def engine_failed_jobs() -> dict:
    """Inspect failed (dead) jobs across all queues.

    Returns:
        List of failed jobs with error details.
    """
    engine = _get_engine()
    if engine is None:
        return {"status": "not_initialized", "jobs": []}

    db = engine.honker_db

    dead = db.query(
        "SELECT id, queue, payload, last_error, attempts, created_at "
        "FROM _honker_dead ORDER BY created_at DESC LIMIT 50"
    )

    return {
        "status": "running",
        "count": len(dead),
        "jobs": [
            {
                "id": j["id"],
                "queue": j["queue"],
                "payload": j["payload"],
                "error": j["last_error"],
                "attempts": j["attempts"],
                "created_at": j["created_at"],
            }
            for j in dead
        ],
    }


@router.get("/changes")
async def engine_change_log(
    status: str | None = None,
    limit: int = 50,
) -> dict:
    """Inspect the change_log (transactional outbox audit trail).

    Args:
        status: Filter by status (pending, applied, failed). All if None.
        limit: Maximum rows to return (default 50, max 200).

    Returns:
        List of change_log entries.
    """
    engine = _get_engine()
    if engine is None:
        return {"status": "not_initialized", "entries": []}

    limit = min(limit, 200)
    db = engine.honker_db

    if status:
        rows = db.query(
            "SELECT id, action, target_id, actor, status, idempotency_key, error, "
            "created_at, applied_at, failed_at "
            "FROM change_log WHERE status = ? ORDER BY id DESC LIMIT ?",
            [status, limit],
        )
    else:
        rows = db.query(
            "SELECT id, action, target_id, actor, status, idempotency_key, error, "
            "created_at, applied_at, failed_at "
            "FROM change_log ORDER BY id DESC LIMIT ?",
            [limit],
        )

    return {
        "status": "running",
        "count": len(rows),
        "entries": [
            {
                "id": r["id"],
                "action": r["action"],
                "target_id": r["target_id"],
                "actor": r["actor"],
                "status": r["status"],
                "idempotency_key": r["idempotency_key"],
                "error": r["error"],
                "created_at": r["created_at"],
                "applied_at": r["applied_at"],
                "failed_at": r["failed_at"],
            }
            for r in rows
        ],
    }
