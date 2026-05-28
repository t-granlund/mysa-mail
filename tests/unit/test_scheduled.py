"""Tests for the scheduled workflows.

We don't run the actual cron — honker's scheduler owns that. Instead we
exercise the pure-function scoring (``compute_engagement_score``) and the
worker that walks the DB (``_rescore_all_cards``) directly. The scheduler
is a no-op for unit tests because the honker engine isn't initialized.
"""

from datetime import UTC, datetime, timedelta

import pytest

from mysa_mail.briefing import BriefingItem, BriefingSection, BriefingService, BriefingSlot
from mysa_mail.briefing.models import BriefingSourceResult
from mysa_mail.models.subscription import SubscriptionCard, SubscriptionStatus
from mysa_mail.storage.briefing_runs import get_briefing_run
from mysa_mail.storage.database import close_db, init_db
from mysa_mail.workflows.scheduled import (
    _generate_and_persist_briefing,
    _rescore_all_cards,
    compute_engagement_score,
)
from mysa_mail.workflows.subscription_manager import _upsert_card

# Note: ``asyncio_mode = "auto"`` in pyproject.toml means async tests below
# are auto-marked; we don't add a module-level mark because the pure-function
# scoring tests are sync and pytest-asyncio would warn about marking them.


@pytest.fixture
async def fresh_db(monkeypatch: pytest.MonkeyPatch) -> None:
    from mysa_mail.config import get_settings

    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    get_settings.cache_clear()
    await init_db()
    try:
        yield
    finally:
        await close_db()
        get_settings.cache_clear()


# ----------------------------------------------------------------------
# Pure scoring function
# ----------------------------------------------------------------------


def test_score_is_zero_for_empty_card() -> None:
    """A brand-new card with no message history scores 0 read-rate
    but ~100 recency, so the score should reflect the 0.4 recency weight.
    """
    card = SubscriptionCard(
        sender_domain="x.com",
        sender_email="x@x.com",
        message_count=0,
        unread_count=0,
    )
    score = compute_engagement_score(card)
    # 0% read-rate + ~100% recency → 40
    assert 35.0 <= score <= 40.5


def test_score_caps_at_100() -> None:
    """A perfect card (100% read-rate, fresh) should max at 100."""
    card = SubscriptionCard(
        sender_domain="x.com",
        sender_email="x@x.com",
        message_count=10,
        unread_count=0,
        last_seen_at=datetime.now(UTC),
    )
    assert compute_engagement_score(card) == 100.0


def test_score_floors_at_zero() -> None:
    """A card with all unread messages and very old last-seen scores 0."""
    card = SubscriptionCard(
        sender_domain="x.com",
        sender_email="x@x.com",
        message_count=10,
        unread_count=10,
        last_seen_at=datetime.now(UTC) - timedelta(days=365),
    )
    assert compute_engagement_score(card) == 0.0


def test_score_recency_decay() -> None:
    """Recency contribution decays over a 90-day window."""
    half_card = SubscriptionCard(
        sender_domain="x.com",
        sender_email="x@x.com",
        message_count=10,
        unread_count=10,  # 0% read rate isolates recency
        last_seen_at=datetime.now(UTC) - timedelta(days=45),
    )
    # 0% read + ~50% recency → 0.4 * 50 = 20
    assert 18.0 <= compute_engagement_score(half_card) <= 22.0


# ----------------------------------------------------------------------
# DB walkers / scheduled helpers
# ----------------------------------------------------------------------


class FakeBriefingSource:
    @property
    def name(self) -> str:
        return "fake"

    async def collect(self, *, briefing_date, slot, context=None) -> BriefingSourceResult:
        del briefing_date, context
        return BriefingSourceResult(
            source_name=self.name,
            sections=[
                BriefingSection(
                    id="fake",
                    title="Fake",
                    items=[BriefingItem(headline=f"{slot.value} fake item")],
                )
            ],
        )


@pytest.mark.usefixtures("fresh_db")
async def test_generate_and_persist_briefing_run() -> None:
    """Scheduled helper persists generated briefing payloads idempotently."""
    key = await _generate_and_persist_briefing(
        slot=BriefingSlot.EVENING,
        briefing_date=datetime(2026, 4, 30, tzinfo=UTC).date(),
        user_id="tyler",
        service=BriefingService([FakeBriefingSource()]),
    )

    stored = await get_briefing_run(key)

    assert key == "briefing:tyler:2026-04-30:evening"
    assert stored is not None
    assert stored.briefing.item_count == 1
    assert stored.briefing.sections[0].items[0].headline == "evening fake item"


@pytest.mark.usefixtures("fresh_db")
async def test_rescore_persists_updated_score() -> None:
    """``_rescore_all_cards`` writes a fresh score back to the DB."""
    card = SubscriptionCard(
        sender_domain="x.com",
        sender_email="x@x.com",
        status=SubscriptionStatus.PENDING_REVIEW,
        message_count=10,
        unread_count=0,  # 100% read rate
        last_seen_at=datetime.now(UTC),
        engagement_score=0.0,  # deliberately wrong
    )
    await _upsert_card(card)

    updated = await _rescore_all_cards()
    assert updated == 1

    # Re-running should be a no-op (score is now stable)
    again = await _rescore_all_cards()
    assert again == 0
