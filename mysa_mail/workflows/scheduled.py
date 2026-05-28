"""Scheduled durable workflows.

This module contains the **business logic** for cron-driven background jobs.
 As of the honker migration (Phase 2), the scheduling decorators live in
``mysa_mail/engine/scheduled.py`` which registers honker ``periodic_task``
entries. This module provides the pure-logic functions that those tasks call.

The old scheduling decorators have been removed; scheduling
now lives in ``mysa_mail/engine/scheduled.py``.

When the honker engine is not running (local dev, unit tests),
these functions are simply not called — honker's scheduler
doesn't tick unless the engine is initialized.
"""

from datetime import date, datetime
from pathlib import Path

from sqlalchemy import select

from mysa_mail.briefing.defaults import build_default_briefing_service
from mysa_mail.briefing.export import StaticBriefingExporter
from mysa_mail.briefing.models import BriefingSlot
from mysa_mail.briefing.service import BriefingService
from mysa_mail.models.subscription import SubscriptionCard
from mysa_mail.storage.briefing_runs import upsert_briefing_run
from mysa_mail.storage.database import SubscriptionCardDB, get_session
from mysa_mail.utils.logging import get_logger
from mysa_mail.workflows.subscription_manager import (
    _model_to_record_kwargs,
    _record_to_model,
)

logger = get_logger(__name__)


# =============================================================================
# Engagement scoring
# =============================================================================


def compute_engagement_score(card: SubscriptionCard) -> float:
    """Compute an engagement score for a subscription card on [0, 100].

    Pure function — no I/O, easy to unit-test. Combines read-rate (60%)
    with recency decay (40%) so a recently-read newsletter scores high
    even if older messages went unread, and a long-stale subscription
    scores low even if past read-rate was good.
    """
    # Read-rate component (0..100). Defaults to 0 for empty cards.
    read_component = card.read_rate

    # Recency component (0..100): 100 if a message arrived today, decays
    # to 0 over 90 days. Anything older than 90 days contributes 0.
    days_old = max(card.days_since_last_email, 0.0)
    recency_component = max(0.0, 100.0 * (1.0 - days_old / 90.0))

    score = 0.6 * read_component + 0.4 * recency_component
    return round(max(0.0, min(100.0, score)), 2)


async def _rescore_all_cards() -> int:
    """Recompute and persist ``engagement_score`` for every card.

    Returns:
        Number of cards updated.
    """
    updated = 0
    async with get_session() as session:
        result = await session.execute(select(SubscriptionCardDB))
        for rec in result.scalars().all():
            card = _record_to_model(rec)
            new_score = compute_engagement_score(card)
            if abs(new_score - card.engagement_score) < 0.01:
                # No-op write avoidance — stable scores skip churn.
                continue
            updated_card = card.model_copy(update={"engagement_score": new_score})
            kwargs = _model_to_record_kwargs(updated_card)
            for key, value in kwargs.items():
                setattr(rec, key, value)
            updated += 1
    return updated


# =============================================================================
# Briefing generation
# =============================================================================


async def _generate_and_persist_briefing(
    *,
    slot: BriefingSlot,
    briefing_date: date,
    user_id: str = "default",
    service: BriefingService | None = None,
    output_dir: Path | None = None,
    keep_count: int = 90,
) -> str:
    """Generate a briefing, optionally export HTML, and persist the run.

    Returns:
        Idempotency key for the persisted briefing run.
    """
    briefing_service = service or build_default_briefing_service()
    briefing = await briefing_service.generate(
        slot=slot,
        briefing_date=briefing_date,
        user_id=user_id,
    )

    html_path = None
    if output_dir is not None:
        export = await StaticBriefingExporter(output_dir).export_current(
            briefing,
            keep_count=keep_count,
        )
        html_path = str(export.current_path)

    stored = await upsert_briefing_run(briefing, html_path=html_path)
    logger.info(
        "Persisted briefing run",
        idempotency_key=stored.idempotency_key,
        slot=slot.value,
        briefing_date=briefing_date.isoformat(),
        item_count=briefing.item_count,
        warnings=len(briefing.warnings),
    )
    return stored.idempotency_key


# =============================================================================
# Scheduled workflows
# =============================================================================


# Migrated to honker scheduler (engine/scheduled.py).
async def rescore_subscription_engagement() -> None:
    """Nightly recompute of every subscription card's engagement score.

    Cron: 03:00 every day. Idempotent — re-running skips cards whose
    score hasn't changed, so a manual replay is safe.
    """
    logger.info("Starting scheduled engagement rescore")
    updated = await _rescore_all_cards()
    logger.info("Engagement rescore complete", cards_updated=updated)


# Migrated to honker scheduler (engine/scheduled.py).
async def generate_morning_briefing() -> None:
    """Generate and persist the morning briefing at 07:00."""
    await _scheduled_briefing_tick(BriefingSlot.MORNING)


# Migrated to honker scheduler (engine/scheduled.py).
async def generate_afternoon_briefing() -> None:
    """Generate and persist the afternoon briefing at 13:00."""
    await _scheduled_briefing_tick(BriefingSlot.AFTERNOON)


# Migrated to honker scheduler (engine/scheduled.py).
async def generate_evening_briefing() -> None:
    """Generate and persist the evening briefing at 20:00."""
    await _scheduled_briefing_tick(BriefingSlot.EVENING)


async def _scheduled_briefing_tick(
    slot: BriefingSlot,
) -> None:
    """Shared scheduled briefing body."""
    logger.info(
        "Scheduled briefing tick fired",
        slot=slot.value,
    )
    await _generate_and_persist_briefing(
        slot=slot,
        briefing_date=date.today(),
    )
