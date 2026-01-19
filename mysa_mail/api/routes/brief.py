"""Daily brief API endpoints.

This module provides endpoints for generating and retrieving
the daily email brief summary.
"""

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from mysa_mail.api.deps import GraphDep, OrchestratorDep
from mysa_mail.models.bucket import ActionBucket
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/brief")


class BriefItem(BaseModel):
    """Single item in the daily brief."""

    message_id: str
    subject: str
    sender: str
    received_at: datetime
    action_buckets: list[str]
    storage_bucket: str
    confidence: float
    preview: str = ""


class DailyBrief(BaseModel):
    """Daily email brief response."""

    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    total_unread: int = 0
    urgent_count: int = 0
    action_required_count: int = 0
    items: list[BriefItem] = Field(default_factory=list)
    summary: dict[str, Any] = Field(default_factory=dict)


@router.get("", response_model=DailyBrief)
async def get_daily_brief(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    limit: int = 20,
) -> DailyBrief:
    """Generate and return the daily email brief.

    Fetches unread messages, classifies them, and returns a prioritized
    summary of emails requiring attention.

    Args:
        graph: Graph client for fetching emails.
        orchestrator: Classification orchestrator.
        limit: Maximum items to include in brief.

    Returns:
        DailyBrief with prioritized email items.
    """
    logger.info("Generating daily brief", limit=limit)

    # Fetch unread messages
    messages = await graph.get_unread_messages(limit=limit)

    items: list[BriefItem] = []
    urgent_count = 0
    action_required_count = 0

    for message in messages:
        # Classify each message
        classification = await orchestrator.classify(message)

        # Count urgent and action required
        if ActionBucket.URGENT in classification.action_buckets:
            urgent_count += 1
        if ActionBucket.ACTION_REQUIRED in classification.action_buckets:
            action_required_count += 1

        item = BriefItem(
            message_id=message.id,
            subject=message.subject,
            sender=message.from_address.display if message.from_address else "Unknown",
            received_at=message.received_at,
            action_buckets=[ab.value for ab in classification.action_buckets],
            storage_bucket=classification.storage_bucket.value,
            confidence=classification.confidence,
            preview=message.body_preview[:200] if message.body_preview else "",
        )
        items.append(item)

    # Sort by priority (urgent first, then action required)
    def sort_key(item: BriefItem) -> tuple[int, datetime]:
        priority = 2
        if "urgent" in item.action_buckets:
            priority = 0
        elif "action_required" in item.action_buckets:
            priority = 1
        return (priority, item.received_at)

    items.sort(key=sort_key)

    # Generate summary
    bucket_counts: dict[str, int] = {}
    for item in items:
        bucket_counts[item.storage_bucket] = bucket_counts.get(item.storage_bucket, 0) + 1

    brief = DailyBrief(
        total_unread=len(messages),
        urgent_count=urgent_count,
        action_required_count=action_required_count,
        items=items[:limit],
        summary={
            "by_bucket": bucket_counts,
            "needs_attention": urgent_count + action_required_count,
        },
    )

    logger.info(
        "Daily brief generated",
        total=len(items),
        urgent=urgent_count,
        action_required=action_required_count,
    )

    return brief
