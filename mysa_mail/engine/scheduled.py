"""Scheduled jobs — canonical set registered at app boot.

Every cron-driven background job is registered here via honker's
``periodic_task`` decorator. The boot path calls ``register_schedules()``
which re-asserts this set and deletes any schedule not listed (STRIDE
mitigation: prevents a compromised process from registering malicious
scheduled tasks).

Migrated from old scheduling decorators in
``workflows/scheduled.py``. The business logic lives in the same module;
this file just wires it to honker's scheduler.

See HONKER_ARCHITECTURE_IMPL.md §6 for the canonical schedule table.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

from honker import crontab, every_s

from mysa_mail.briefing.models import BriefingSlot
from mysa_mail.engine.alpha_risk import HONKER_SCHEDULER_RISK_ACCEPTED
from mysa_mail.engine.core import Engine
from mysa_mail.utils.logging import get_logger
from mysa_mail.workflows.scheduled import (
    _generate_and_persist_briefing,
    _rescore_all_cards,
)

logger = get_logger(__name__)

assert HONKER_SCHEDULER_RISK_ACCEPTED

# ── Canonical schedule table ────────────────────────────────────────────
# This is the single source of truth. If you add a schedule, add it here.
# The fitness function ``test_scheduled_intervals_floor_30s`` enforces
# the minimum interval.

_CANONICAL_SCHEDULES: list[dict] = []  # populated by _register_all()


def _register_all(engine: Engine) -> None:
    """Register all canonical periodic tasks on the engine's honker db.

    Called once at boot by ``register_schedules()``.
    """
    db = engine.honker_db
    graph_ops = engine.graph_ops

    # ── Nightly engagement rescore: 03:00 ──────────────────────────────
    @db.periodic_task(crontab("0 3 * * *"), queue="graph-ops")
    async def rescore_subscription_engagement() -> None:
        """Nightly recompute of every subscription card's engagement score."""
        logger.info("Starting scheduled engagement rescore (honker)")
        updated = await _rescore_all_cards()
        logger.info("Engagement rescore complete", cards_updated=updated)

    _CANONICAL_SCHEDULES.append({"name": "rescore_subscription_engagement", "cron": "0 3 * * *"})

    # ── Morning briefing: 07:00 ─────────────────────────────────────────
    @db.periodic_task(crontab("0 7 * * *"), queue="graph-ops")
    async def generate_morning_briefing() -> None:
        """Generate and persist the morning briefing."""
        logger.info("Scheduled briefing tick fired", slot="morning")
        await _generate_and_persist_briefing(
            slot=BriefingSlot.MORNING,
            briefing_date=date.today(),
        )

    _CANONICAL_SCHEDULES.append({"name": "generate_morning_briefing", "cron": "0 7 * * *"})

    # ── Afternoon briefing: 13:00 ──────────────────────────────────────
    @db.periodic_task(crontab("0 13 * * *"), queue="graph-ops")
    async def generate_afternoon_briefing() -> None:
        """Generate and persist the afternoon briefing."""
        logger.info("Scheduled briefing tick fired", slot="afternoon")
        await _generate_and_persist_briefing(
            slot=BriefingSlot.AFTERNOON,
        briefing_date=date.today(),
        )

    _CANONICAL_SCHEDULES.append({"name": "generate_afternoon_briefing", "cron": "0 13 * * *"})

    # ── Evening briefing: 20:00 ──────────────────────────────────────
    @db.periodic_task(crontab("0 20 * * *"), queue="graph-ops")
    async def generate_evening_briefing() -> None:
        """Generate and persist the evening briefing."""
        logger.info("Scheduled briefing tick fired", slot="evening")
        await _generate_and_persist_briefing(
            slot=BriefingSlot.EVENING,
            briefing_date=date.today(),
        )

    _CANONICAL_SCHEDULES.append({"name": "generate_evening_briefing", "cron": "0 20 * * *"})

    # ── Approval expiry sweep: every 1 hour ─────────────────────────────
    # Replaces the old durable-sleep expiry watcher with a simpler
    # periodic sweep. Honker doesn't have durable sleep; instead we
    # run a sweep every hour that bulk-marks any past-due pending
    # approvals as expired. This is actually MORE robust because:
    #   1. No single point of failure (durable sleep can miss if the
    #      scheduler is down at the exact expiry moment).
    #   2. Catches any approvals that slipped through the cracks.
    #   3. Simpler to reason about — no workflow state to manage.
    @db.periodic_task(every_s(3600), queue="graph-ops")
    async def sweep_approval_expirations() -> None:
        """Periodic sweep: mark past-due pending approvals as expired."""
        from mysa_mail.workflows.approval import _mark_expired_if_pending
        from mysa_mail.storage.database import PendingApprovalDB, get_session
        from sqlalchemy import select

        now = datetime.now(UTC)
        count = 0
        async with get_session() as session:
            stmt = select(PendingApprovalDB).where(
                PendingApprovalDB.status == "pending"
            )
            result = await session.execute(stmt)
            for rec in result.scalars().all():
                if rec.expires_at and now > rec.expires_at.replace(tzinfo=UTC) if rec.expires_at.tzinfo is None else rec.expires_at:
                    await _mark_expired_if_pending(str(rec.id))
                    count += 1

        if count > 0:
            logger.info("Approval expiry sweep", expired_count=count)

    _CANONICAL_SCHEDULES.append({"name": "sweep_approval_expirations", "cron": "every_s(3600)"})

    logger.info(
        "Honker schedules registered",
        count=len(_CANONICAL_SCHEDULES),
        names=[s["name"] for s in _CANONICAL_SCHEDULES],
    )


def register_schedules(engine: Engine) -> None:
    """Register the canonical schedule set and prune stale entries.

    Called once at boot by the FastAPI lifespan. Re-asserts the
    canonical set and deletes any schedule not listed (STRIDE
    mitigation: prevents a compromised process from registering
    malicious scheduled tasks).
    """
    _register_all(engine)

    # STRIDE cleanup: delete schedules not in the canonical set.
    # Honker stores fully-qualified names like
    # "mysa_mail.engine.scheduled._register_all.<locals>.rescore_subscription_engagement".
    # We match by suffix (the short function name) to handle this.
    db = engine.honker_db
    canonical_names = {s["name"] for s in _CANONICAL_SCHEDULES}
    existing = db.query("SELECT name FROM _honker_scheduler_tasks")
    for row in existing:
        # Extract the short name from the dotted path
        # e.g. "...locals>.rescore_subscription_engagement" → "rescore_subscription_engagement"
        stored_name = row["name"]
        short_name = stored_name.rsplit(".", 1)[-1] if "." in stored_name else stored_name
        if short_name not in canonical_names:
            with db.transaction() as tx:
                tx.execute(
                    "DELETE FROM _honker_scheduler_tasks WHERE name = ?",
                    [stored_name],
                )
            logger.warning(
                "Pruned stale schedule",
                name=stored_name,
                reason="not in canonical set",
            )

    logger.info("Schedule registration + STRIDE cleanup complete")
