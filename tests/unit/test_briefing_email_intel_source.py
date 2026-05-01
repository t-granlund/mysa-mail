"""Tests for email-intelligence briefing source."""

from datetime import UTC, date, datetime

from mysa_mail.briefing import BriefingSlot
from mysa_mail.briefing.sources.email_intel import (
    EmailIntelBriefingSource,
    EmailIntelItem,
    EmailIntelKind,
)


async def test_email_intel_groups_items_by_kind() -> None:
    """Email intelligence becomes separate briefing sections."""

    async def loader() -> list[EmailIntelItem]:
        return [
            EmailIntelItem(
                message_id="urgent1",
                subject="Production outage",
                sender="Ops",
                kind=EmailIntelKind.URGENT,
                reason="Contains outage and ASAP language",
                confidence=0.94,
                received_at=datetime(2026, 4, 30, 8, 30, tzinfo=UTC),
            ),
            EmailIntelItem(
                message_id="action1",
                subject="Approve proposal",
                sender="Vendor",
                kind=EmailIntelKind.ACTION_REQUIRED,
                reason="Direct approval request",
            ),
            EmailIntelItem(
                message_id="wait1",
                subject="Following up",
                sender="Tyler",
                kind=EmailIntelKind.WAITING_ON,
                reason="Thread awaiting response",
            ),
        ]

    result = await EmailIntelBriefingSource(loader).collect(
        briefing_date=date(2026, 4, 30),
        slot=BriefingSlot.MORNING,
    )

    assert [section.id for section in result.sections] == [
        "email_urgent",
        "email_action",
        "email_waiting",
    ]
    urgent = result.sections[0].items[0]
    assert urgent.priority.value == "high"
    assert urgent.headline == "Ops: Production outage"
    assert urgent.metadata["confidence"] == 0.94
    assert "operational risk" in urgent.why_it_matters


async def test_email_intel_respects_max_per_section() -> None:
    """Source avoids giant briefing sections."""

    async def loader() -> list[EmailIntelItem]:
        return [
            EmailIntelItem(
                message_id=str(i),
                subject=f"Thing {i}",
                sender="Sender",
                kind=EmailIntelKind.ACTION_REQUIRED,
                reason="Needs action",
            )
            for i in range(5)
        ]

    result = await EmailIntelBriefingSource(loader, max_per_section=2).collect(
        briefing_date=date(2026, 4, 30),
        slot=BriefingSlot.MORNING,
    )

    assert len(result.sections) == 1
    assert len(result.sections[0].items) == 2
