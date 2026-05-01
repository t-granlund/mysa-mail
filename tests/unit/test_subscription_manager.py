"""Tests for the DB-backed durable SubscriptionManager (Phase 3).

Verifies the durability promise: cards survive across instances, which
was impossible under the previous in-memory ``self._cards`` dict.
"""

import pytest

from mysa_mail.models.bucket import StorageBucket  # noqa: F401  — used indirectly
from mysa_mail.models.email import EmailAddress, EmailMessage
from mysa_mail.models.subscription import (
    SubscriptionFrequency,
    SubscriptionStatus,
)
from mysa_mail.storage.database import close_db, init_db
from mysa_mail.workflows.subscription_manager import SubscriptionManager

pytestmark = pytest.mark.asyncio


@pytest.fixture
async def fresh_db(monkeypatch: pytest.MonkeyPatch) -> None:
    """Isolated in-memory SQLite per test."""
    from mysa_mail.config import get_settings

    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    get_settings.cache_clear()
    await init_db()
    try:
        yield
    finally:
        await close_db()
        get_settings.cache_clear()


def _make_message(
    *,
    sender_email: str = "newsletter@example.com",
    sender_name: str = "Example Newsletter",
    subject: str = "Issue #1",
    is_read: bool = False,
) -> EmailMessage:
    """Build a minimal EmailMessage suitable for subscription tracking."""
    from datetime import UTC, datetime
    from uuid import uuid4

    return EmailMessage(
        id=f"AAMk{uuid4().hex[:20]}",
        conversation_id=f"conv_{uuid4().hex[:8]}",
        subject=subject,
        from_address=EmailAddress(email=sender_email, name=sender_name),
        to_addresses=[EmailAddress(email="me@example.com")],
        body_preview="hello there",
        body_content="hello there",
        body_type="text",
        received_at=datetime.now(UTC),
        is_read=is_read,
    )


async def test_card_persists_across_instances(fresh_db: None) -> None:
    """Tracking a subscription via one instance shows up in another."""
    writer = SubscriptionManager()
    msg = _make_message()
    card = await writer.track_subscription(msg, signals=[])

    reader = SubscriptionManager()
    found = await reader.get_card(card.id)

    assert found is not None
    assert found.id == card.id
    assert found.sender_email == msg.from_address.email


async def test_track_existing_increments_message_count(fresh_db: None) -> None:
    """Tracking the same sender twice updates the existing card."""
    mgr = SubscriptionManager()
    first = await mgr.track_subscription(
        _make_message(subject="Issue #1"), signals=[]
    )
    second = await mgr.track_subscription(
        _make_message(subject="Issue #2"), signals=[]
    )

    assert first.id == second.id
    assert second.message_count == 2
    assert "Issue #2" in second.sample_subjects


async def test_get_card_by_sender_is_case_insensitive(fresh_db: None) -> None:
    """Lookups normalize email casing."""
    mgr = SubscriptionManager()
    await mgr.track_subscription(
        _make_message(sender_email="news@Example.COM"), signals=[]
    )

    found = await mgr.get_card_by_sender("news@example.com")
    assert found is not None


async def test_keep_subscription_transitions_status(fresh_db: None) -> None:
    """``keep_subscription`` moves a card to KEPT."""
    mgr = SubscriptionManager()
    card = await mgr.track_subscription(_make_message(), signals=[])
    kept = await mgr.keep_subscription(card.id)

    assert kept.status == SubscriptionStatus.KEPT


async def test_unsubscribe_transitions_status(fresh_db: None) -> None:
    """``unsubscribe`` moves a card to UNSUBSCRIBED."""
    mgr = SubscriptionManager()
    card = await mgr.track_subscription(_make_message(), signals=[])
    unsub = await mgr.unsubscribe(card.id)

    assert unsub.status == SubscriptionStatus.UNSUBSCRIBED


async def test_block_sender_transitions_status(fresh_db: None) -> None:
    """``block_sender`` moves a card to BLOCKED."""
    mgr = SubscriptionManager()
    card = await mgr.track_subscription(_make_message(), signals=[])
    blocked = await mgr.block_sender(card.id)

    assert blocked.status == SubscriptionStatus.BLOCKED


async def test_update_frequency_persists(fresh_db: None) -> None:
    """Frequency changes survive the round-trip through the DB."""
    mgr = SubscriptionManager()
    card = await mgr.track_subscription(_make_message(), signals=[])
    updated = await mgr.update_frequency(card.id, SubscriptionFrequency.WEEKLY)
    assert updated.frequency == SubscriptionFrequency.WEEKLY

    reader = SubscriptionManager()
    fetched = await reader.get_card(card.id)
    assert fetched is not None
    assert fetched.frequency == SubscriptionFrequency.WEEKLY


async def test_get_all_cards_filters_by_status(fresh_db: None) -> None:
    """The status filter narrows results."""
    mgr = SubscriptionManager()
    a = await mgr.track_subscription(
        _make_message(sender_email="a@x.com"), signals=[]
    )
    b = await mgr.track_subscription(
        _make_message(sender_email="b@x.com"), signals=[]
    )
    await mgr.keep_subscription(a.id)
    # b stays PENDING_REVIEW

    pending = await mgr.get_pending_review()
    pending_ids = {c.id for c in pending}
    assert b.id in pending_ids
    assert a.id not in pending_ids


async def test_unknown_card_raises(fresh_db: None) -> None:
    """State transitions on a missing card raise ValueError."""
    from uuid import uuid4

    mgr = SubscriptionManager()
    with pytest.raises(ValueError, match="not found"):
        await mgr.keep_subscription(uuid4())
