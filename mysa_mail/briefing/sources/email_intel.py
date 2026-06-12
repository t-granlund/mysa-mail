"""Email intelligence briefing source.

This source is the adapter seam between Mysa Mail's existing email classifier
world and the new personal-intelligence briefing format. It is provider-neutral
on purpose: Graph-specific fetching/classification can feed these records later.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any

from mysa_mail.briefing.models import (
    BriefingItem,
    BriefingPriority,
    BriefingSection,
    BriefingSlot,
    BriefingSourceResult,
)
from mysa_mail.briefing.protocol import BriefingSource


class EmailIntelKind(StrEnum):
    """Briefing buckets for email-derived intelligence."""

    URGENT = "urgent"
    ACTION_REQUIRED = "action_required"
    WAITING_ON = "waiting_on"
    SUBSCRIPTION_REVIEW = "subscription_review"


@dataclass(frozen=True)
class EmailIntelItem:
    """Provider-neutral email summary item for briefings."""

    message_id: str
    subject: str
    sender: str
    kind: EmailIntelKind
    reason: str
    recommended_action: str | None = None
    received_at: datetime | None = None
    confidence: float | None = None
    link: str | None = None


EmailIntelLoader = Callable[[], Awaitable[list[EmailIntelItem]]]


class EmailIntelBriefingSource(BriefingSource):
    """Convert email intelligence items into briefing sections."""

    def __init__(self, loader: EmailIntelLoader, *, max_per_section: int = 5) -> None:
        self._loader = loader
        self.max_per_section = max_per_section

    @property
    def name(self) -> str:
        return "email.intel"

    async def collect(
        self,
        *,
        briefing_date: Any,
        slot: BriefingSlot,
        context: dict[str, Any] | None = None,
    ) -> BriefingSourceResult:
        del briefing_date, slot, context
        items = await self._loader()
        sections = []
        for kind in EmailIntelKind:
            group = [item for item in items if item.kind == kind][: self.max_per_section]
            if group:
                sections.append(_section(kind, group))
        return BriefingSourceResult(
            source_name=self.name,
            sections=sections,
            metadata={"item_count": len(items), "max_per_section": self.max_per_section},
        )


def _section(kind: EmailIntelKind, items: list[EmailIntelItem]) -> BriefingSection:
    config = {
        EmailIntelKind.URGENT: ("email_urgent", "Urgent Email", "🔥", False),
        EmailIntelKind.ACTION_REQUIRED: ("email_action", "Action Required", "🎯", False),
        EmailIntelKind.WAITING_ON: ("email_waiting", "Waiting On", "⏳", True),
        EmailIntelKind.SUBSCRIPTION_REVIEW: (
            "email_subscriptions",
            "Subscriptions to Review",
            "📰",
            True,
        ),
    }[kind]
    section_id, title, icon, collapsed = config
    return BriefingSection(
        id=section_id,
        title=title,
        icon=icon,
        collapsed_by_default=collapsed,
        items=[_item(item) for item in items],
        metadata={"kind": kind.value},
    )


def _item(item: EmailIntelItem) -> BriefingItem:
    return BriefingItem(
        headline=f"{item.sender}: {item.subject}",
        summary=item.reason,
        why_it_matters=_why(item.kind),
        recommended_action=item.recommended_action or _default_action(item.kind),
        priority=_priority(item.kind),
        metadata={
            "message_id": item.message_id,
            "kind": item.kind.value,
            "received_at": item.received_at.isoformat() if item.received_at else None,
            "confidence": item.confidence,
            "link": item.link,
        },
    )


def _priority(kind: EmailIntelKind) -> BriefingPriority:
    return {
        EmailIntelKind.URGENT: BriefingPriority.HIGH,
        EmailIntelKind.ACTION_REQUIRED: BriefingPriority.MEDIUM,
        EmailIntelKind.WAITING_ON: BriefingPriority.MEDIUM,
        EmailIntelKind.SUBSCRIPTION_REVIEW: BriefingPriority.LOW,
    }[kind]


def _why(kind: EmailIntelKind) -> str:
    return {
        EmailIntelKind.URGENT: (
            "This email is time-sensitive and could create operational risk if ignored."
        ),
        EmailIntelKind.ACTION_REQUIRED: (
            "This email likely needs a reply, decision, or concrete next step."
        ),
        EmailIntelKind.WAITING_ON: (
            "This thread may be blocked until someone responds or follows through."
        ),
        EmailIntelKind.SUBSCRIPTION_REVIEW: (
            "Low-value subscriptions create inbox noise and hide important signal."
        ),
    }[kind]


def _default_action(kind: EmailIntelKind) -> str:
    return {
        EmailIntelKind.URGENT: "Open and handle this before lower-priority work.",
        EmailIntelKind.ACTION_REQUIRED: "Reply, delegate, or turn it into a task.",
        EmailIntelKind.WAITING_ON: "Follow up or confirm whether this is still blocked.",
        EmailIntelKind.SUBSCRIPTION_REVIEW: "Keep, unsubscribe, or block the sender.",
    }[kind]
