"""Microsoft Graph backed email-intelligence loader.

Fetches recent inbox messages, classifies them with Mysa's existing classifier,
and adapts results into briefing-native ``EmailIntelItem`` records.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from mysa_mail.briefing.sources.email_intel import EmailIntelItem, EmailIntelKind
from mysa_mail.classifiers.orchestrator import ClassificationOrchestrator
from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.classification import ClassificationResult
from mysa_mail.models.email import EmailMessage
from mysa_mail.services.graph_client import GraphClient


@dataclass(frozen=True)
class GraphEmailIntelLoader:
    """Load briefing email intelligence from Microsoft Graph inbox messages."""

    graph: GraphClient
    orchestrator: ClassificationOrchestrator
    limit: int = 25
    unread_only: bool = True

    async def __call__(self) -> list[EmailIntelItem]:
        messages = await self._messages()
        results = await self.orchestrator.classify_batch(messages)
        by_id = {message.id: message for message in messages}
        return [
            item
            for result in results.results
            if (item := _to_email_intel_item(by_id[result.message_id], result)) is not None
        ]

    async def _messages(self) -> list[EmailMessage]:
        if self.unread_only:
            return await self.graph.get_unread_messages(limit=self.limit, include_headers=True)
        return await self.graph.get_inbox_messages(limit=self.limit, include_headers=True)


def _to_email_intel_item(
    message: EmailMessage,
    result: ClassificationResult,
) -> EmailIntelItem | None:
    kind = _kind(result)
    if kind is None:
        return None
    return EmailIntelItem(
        message_id=message.id,
        subject=message.subject or "(no subject)",
        sender=_sender(message),
        kind=kind,
        reason=_reason(message, result),
        recommended_action=_recommended_action(kind, result),
        received_at=message.received_at,
        confidence=result.confidence,
        link=message.web_link,
    )


def _kind(result: ClassificationResult) -> EmailIntelKind | None:
    buckets = set(result.action_buckets)
    if ActionBucket.URGENT in buckets:
        return EmailIntelKind.URGENT
    if ActionBucket.ACTION_REQUIRED in buckets or ActionBucket.DELEGATE in buckets:
        return EmailIntelKind.ACTION_REQUIRED
    if ActionBucket.WAITING_ON in buckets:
        return EmailIntelKind.WAITING_ON
    if result.storage_bucket == StorageBucket.SUBSCRIPTIONS_REVIEW:
        return EmailIntelKind.SUBSCRIPTION_REVIEW
    return None


def _sender(message: EmailMessage) -> str:
    if message.from_address is None:
        return "Unknown sender"
    return message.from_address.name or message.from_address.email


def _reason(message: EmailMessage, result: ClassificationResult) -> str:
    reasons = [reason.display_name for reason in result.reason_codes]
    if reasons:
        return ", ".join(reasons)
    if message.body_preview:
        return message.body_preview[:180]
    return "Classified as relevant to today's briefing."


def _recommended_action(kind: EmailIntelKind, result: ClassificationResult) -> str | None:
    if result.suggested_actions:
        return result.suggested_actions[0]
    defaults = {
        EmailIntelKind.URGENT: "Open this first and decide the next action.",
        EmailIntelKind.ACTION_REQUIRED: "Reply, delegate, or convert this into a task.",
        EmailIntelKind.WAITING_ON: "Follow up or confirm whether this is still blocked.",
        EmailIntelKind.SUBSCRIPTION_REVIEW: (
            "Keep, unsubscribe, or move this sender to low priority."
        ),
    }
    return defaults[kind]


__all__: Sequence[str] = ("GraphEmailIntelLoader",)
