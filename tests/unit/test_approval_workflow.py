"""Tests for the DB-backed durable ApprovalWorkflow (Phase 2).

These tests verify that approvals survive across ``ApprovalWorkflow``
instances, which is the key durability property delivered by Phase 2:
in the previous in-memory implementation, every new instance had an
empty ``self._pending`` dict and approvals silently disappeared on
restart.

We don't run a real DBOS Postgres instance here. The expiry watcher's
durable timer is exercised in DBOS's own test suite; here we only verify
that:

1. State persists across class instances (DB-backed storage).
2. Lazy expiration on read is correct (the safety net for envs without
   the DBOS expiry watcher).
3. The approve / reject / cancel state machine is enforced.
"""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from mysa_mail.storage.database import close_db, init_db
from mysa_mail.workflows.approval import (
    ApprovalAction,
    ApprovalStatus,
    ApprovalWorkflow,
)

pytestmark = pytest.mark.asyncio


@pytest.fixture
async def fresh_db(monkeypatch: pytest.MonkeyPatch) -> None:
    """Initialize an isolated in-memory SQLite DB per test.

    Uses ``monkeypatch.setenv`` + ``get_settings.cache_clear()`` so the
    settings singleton picks up the override. We use a unique URL per
    test to avoid cross-test contamination from connection pooling.
    """
    from mysa_mail.config import get_settings

    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    get_settings.cache_clear()
    await init_db()
    try:
        yield
    finally:
        await close_db()
        get_settings.cache_clear()


async def test_approval_persists_across_instances(fresh_db: None) -> None:
    """An approval written by one instance is visible to another.

    This is the core durability property — the old in-memory ``_pending``
    dict made this assertion impossible to satisfy.
    """
    writer = ApprovalWorkflow()
    pending = await writer.create_approval(
        action=ApprovalAction.UNSUBSCRIBE,
        target_id="sub-123",
        target_description="Acme Newsletter",
        requested_by="tyler@example.com",
    )

    # Brand-new instance — would have an empty in-memory dict in v1
    reader = ApprovalWorkflow()
    found = await reader.get_approval(pending.id)

    assert found is not None
    assert found.id == pending.id
    assert found.status == ApprovalStatus.PENDING
    assert found.action == ApprovalAction.UNSUBSCRIBE
    assert found.target_id == "sub-123"
    assert found.requested_by == "tyler@example.com"


async def test_approve_transitions_to_approved(fresh_db: None) -> None:
    """A pending approval can be approved, with reviewer metadata set."""
    wf = ApprovalWorkflow()
    pending = await wf.create_approval(
        action=ApprovalAction.DELETE_MESSAGES,
        target_id="msg-1",
    )

    approved = await wf.approve(pending.id, user_id="reviewer@example.com", note="LGTM")

    assert approved.status == ApprovalStatus.APPROVED
    assert approved.reviewed_by == "reviewer@example.com"
    assert approved.review_note == "LGTM"
    assert approved.reviewed_at is not None


async def test_reject_transitions_to_rejected(fresh_db: None) -> None:
    """A pending approval can be rejected."""
    wf = ApprovalWorkflow()
    pending = await wf.create_approval(
        action=ApprovalAction.BLOCK_SENDER,
        target_id="spammer@example.com",
    )

    rejected = await wf.reject(pending.id, user_id="reviewer@example.com", note="Nope")

    assert rejected.status == ApprovalStatus.REJECTED
    assert rejected.review_note == "Nope"


async def test_cancel_transitions_to_cancelled(fresh_db: None) -> None:
    """A pending approval can be cancelled by the requester."""
    wf = ApprovalWorkflow()
    pending = await wf.create_approval(
        action=ApprovalAction.MOVE_BATCH,
        target_id="batch-7",
    )

    cancelled = await wf.cancel(pending.id, user_id="tyler@example.com")

    assert cancelled.status == ApprovalStatus.CANCELLED


async def test_double_approve_raises(fresh_db: None) -> None:
    """Approving an already-reviewed approval raises ValueError."""
    wf = ApprovalWorkflow()
    pending = await wf.create_approval(
        action=ApprovalAction.CREATE_RULE,
        target_id="rule-x",
    )
    await wf.approve(pending.id, user_id="r1")

    with pytest.raises(ValueError, match="not pending"):
        await wf.approve(pending.id, user_id="r2")


async def test_get_unknown_returns_none(fresh_db: None) -> None:
    """Looking up a non-existent approval returns None, not an exception."""
    from uuid import uuid4

    wf = ApprovalWorkflow()
    assert await wf.get_approval(uuid4()) is None


async def test_lazy_expiry_on_read(fresh_db: None) -> None:
    """A pending approval past its ``expires_at`` is reported as EXPIRED.

    This is the safety net that runs even if the DBOS expiry watcher is
    not active (e.g. dev SQLite + no Postgres).
    """
    wf = ApprovalWorkflow()
    pending = await wf.create_approval(
        action=ApprovalAction.BULK_ARCHIVE,
        target_id="bulk-1",
        expires_in_days=0,  # already expired by the time we read it
    )

    # Force-read after a tick so the expires_at is definitively in the past
    await asyncio.sleep(0.01)
    found = await wf.get_approval(pending.id)
    assert found is not None
    assert found.status == ApprovalStatus.EXPIRED


async def test_approve_after_expiry_raises(fresh_db: None) -> None:
    """Cannot approve an already-expired request."""
    wf = ApprovalWorkflow()
    pending = await wf.create_approval(
        action=ApprovalAction.UNSUBSCRIBE,
        target_id="late-1",
        expires_in_days=0,
    )
    await asyncio.sleep(0.01)

    with pytest.raises(ValueError, match="expired"):
        await wf.approve(pending.id, user_id="reviewer")


async def test_get_pending_filters_expired(fresh_db: None) -> None:
    """``get_pending_approvals`` does not return rows past their expiry."""
    wf = ApprovalWorkflow()
    fresh = await wf.create_approval(
        action=ApprovalAction.UNSUBSCRIBE, target_id="fresh"
    )
    expired = await wf.create_approval(
        action=ApprovalAction.UNSUBSCRIBE, target_id="stale", expires_in_days=0
    )
    await asyncio.sleep(0.01)

    pending_list = await wf.get_pending_approvals()
    pending_ids = {a.id for a in pending_list}

    assert fresh.id in pending_ids
    assert expired.id not in pending_ids


async def test_get_pending_filters_by_action(fresh_db: None) -> None:
    """The action filter narrows results to a single action type."""
    wf = ApprovalWorkflow()
    a = await wf.create_approval(action=ApprovalAction.UNSUBSCRIBE, target_id="a")
    b = await wf.create_approval(action=ApprovalAction.DELETE_MESSAGES, target_id="b")

    only_unsub = await wf.get_pending_approvals(action=ApprovalAction.UNSUBSCRIBE)
    ids = {x.id for x in only_unsub}
    assert a.id in ids
    assert b.id not in ids


async def test_get_stats_reflects_state_machine(fresh_db: None) -> None:
    """``get_stats`` returns one entry per status with correct counts."""
    wf = ApprovalWorkflow()
    p1 = await wf.create_approval(action=ApprovalAction.UNSUBSCRIBE, target_id="t1")
    p2 = await wf.create_approval(action=ApprovalAction.UNSUBSCRIBE, target_id="t2")
    p3 = await wf.create_approval(action=ApprovalAction.UNSUBSCRIBE, target_id="t3")
    await wf.approve(p1.id, user_id="r")
    await wf.reject(p2.id, user_id="r")

    stats = await wf.get_stats()
    assert stats["approved"] == 1
    assert stats["rejected"] == 1
    assert stats["pending"] == 1
    assert p3.status == ApprovalStatus.PENDING  # sanity
