"""Tests for persisted briefing runs."""

from datetime import date

import pytest

from mysa_mail.briefing import BriefingSlot
from mysa_mail.briefing.defaults import sample_briefing
from mysa_mail.storage.briefing_runs import (
    get_briefing_run,
    get_latest_briefing_run,
    upsert_briefing_run,
)
from mysa_mail.storage.database import close_db, init_db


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


async def test_upsert_and_fetch_briefing_run(fresh_db: None) -> None:
    """A generated briefing can be persisted and loaded by idempotency key."""
    briefing = sample_briefing(
        slot=BriefingSlot.MORNING,
        briefing_date=date(2026, 4, 30),
        user_id="tyler",
    )

    stored = await upsert_briefing_run(briefing, html_path="/tmp/Current.html")
    fetched = await get_briefing_run(stored.idempotency_key)

    assert fetched is not None
    assert fetched.idempotency_key == briefing.idempotency_key
    assert fetched.html_path == "/tmp/Current.html"
    assert fetched.briefing.item_count == 8
    assert fetched.briefing.sections[0].id == "right_now"


async def test_upsert_replaces_same_idempotency_key(fresh_db: None) -> None:
    """Re-running a slot updates the existing record instead of duplicating."""
    briefing = sample_briefing(
        slot=BriefingSlot.MORNING,
        briefing_date=date(2026, 4, 30),
        user_id="tyler",
    )

    await upsert_briefing_run(briefing, html_path="old.html")
    await upsert_briefing_run(briefing, html_path="new.html")
    fetched = await get_latest_briefing_run(
        user_id="tyler",
        slot=BriefingSlot.MORNING,
        briefing_date=date(2026, 4, 30),
    )

    assert fetched is not None
    assert fetched.html_path == "new.html"
