"""Daily brief API endpoints.

This module provides endpoints for generating and retrieving
the daily email brief summary, bucket summaries, and filtered message lists.
"""

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from mysa_mail.api.deps import GraphDep, OrchestratorDep
from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/brief")


# =============================================================================
# Response Models (matching frontend types)
# =============================================================================


class EmailAddressResponse(BaseModel):
    """Email address with display name."""

    name: str | None = None
    address: str


class RecipientResponse(BaseModel):
    """Recipient wrapper."""

    emailAddress: EmailAddressResponse


class ClassificationSignalsResponse(BaseModel):
    """Classification signals."""

    senderDomain: str | None = None
    senderEmail: str | None = None
    hasAttachments: bool = False
    matchedPatterns: list[str] = Field(default_factory=list)


class ClassificationResponse(BaseModel):
    """Classification result."""

    bucket: str
    overlayTags: list[str]
    confidence: float
    reasonCode: str
    reasonText: str
    signals: ClassificationSignalsResponse
    matchedRules: list[str] = Field(default_factory=list)


class EmailFlagResponse(BaseModel):
    """Email flag status."""

    flagStatus: str = "notFlagged"


class ClassifiedMessageResponse(BaseModel):
    """Email with classification data."""

    id: str
    conversationId: str | None = None
    subject: str
    bodyPreview: str = ""
    from_: RecipientResponse = Field(alias="from")
    toRecipients: list[RecipientResponse] = Field(default_factory=list)
    ccRecipients: list[RecipientResponse] = Field(default_factory=list)
    receivedDateTime: str
    isRead: bool = False
    hasAttachments: bool = False
    importance: str = "normal"
    flag: EmailFlagResponse = Field(default_factory=EmailFlagResponse)
    classification: ClassificationResponse

    model_config = ConfigDict(populate_by_name=True)


class SenderCount(BaseModel):
    """Sender with message count."""

    email: str
    count: int


class BucketSummaryResponse(BaseModel):
    """Bucket summary for brief."""

    bucket: str
    totalCount: int
    unreadCount: int
    oldestUnread: str | None = None
    topSenders: list[SenderCount] = Field(default_factory=list)


class DailyBriefResponse(BaseModel):
    """Daily brief data - matches frontend DailyBrief interface."""

    date: str
    urgent: list[ClassifiedMessageResponse]
    actionRequired: list[ClassifiedMessageResponse]
    waitingOn: list[ClassifiedMessageResponse]
    bucketSummary: list[BucketSummaryResponse]
    totalUnread: int
    totalProcessedToday: int
    insights: list[str] = Field(default_factory=list)


class WeeklySummaryResponse(BaseModel):
    """Weekly summary response."""

    totalProcessed: int
    byBucket: dict[str, int]
    topSenders: list[SenderCount]
    busiestDay: str
    averageDailyCount: float


# =============================================================================
# Helper Functions
# =============================================================================


def _format_classified_message(
    message: Any,
    classification: Any,
) -> ClassifiedMessageResponse:
    """Convert message and classification to response format."""
    from_addr = message.from_address
    return ClassifiedMessageResponse(
        id=message.id,
        conversationId=message.conversation_id,
        subject=message.subject,
        bodyPreview=message.body_preview[:200] if message.body_preview else "",
        **{
            "from": RecipientResponse(
                emailAddress=EmailAddressResponse(
                    name=from_addr.name if from_addr else None,
                    address=from_addr.email if from_addr else "unknown",
                )
            )
        },
        toRecipients=[],
        ccRecipients=[],
        receivedDateTime=message.received_at.isoformat(),
        isRead=message.is_read,
        hasAttachments=message.has_attachments,
        importance=message.importance,
        flag=EmailFlagResponse(flagStatus="notFlagged"),
        classification=ClassificationResponse(
            bucket=classification.storage_bucket.value,
            overlayTags=[ab.value for ab in classification.action_buckets],
            confidence=classification.confidence,
            reasonCode=(
                classification.primary_reason.value if classification.primary_reason else "unknown"
            ),
            reasonText=(
                classification.primary_reason.display_name if classification.primary_reason else ""
            ),
            signals=ClassificationSignalsResponse(
                senderDomain=message.sender_domain,
                senderEmail=from_addr.email if from_addr else None,
                hasAttachments=message.has_attachments,
            ),
            matchedRules=[],
        ),
    )


# =============================================================================
# Brief Endpoints
# =============================================================================


@router.get("/today", response_model=DailyBriefResponse)
async def get_today_brief(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    limit: int = Query(default=50, ge=1, le=200),
) -> DailyBriefResponse:
    """Get today's daily brief.

    Returns prioritized email summary including urgent items,
    action required items, and bucket summaries.
    """
    logger.info("Generating today's brief", limit=limit)

    messages = await graph.get_unread_messages(limit=limit)

    urgent: list[ClassifiedMessageResponse] = []
    action_required: list[ClassifiedMessageResponse] = []
    waiting_on: list[ClassifiedMessageResponse] = []
    bucket_counts: dict[str, dict[str, Any]] = {}
    sender_counts: dict[str, dict[str, int]] = {}

    for message in messages:
        classification = await orchestrator.classify(message)
        formatted = _format_classified_message(message, classification)

        # Track bucket counts
        bucket_key = classification.storage_bucket.value
        if bucket_key not in bucket_counts:
            bucket_counts[bucket_key] = {"total": 0, "unread": 0, "oldest": None}
            sender_counts[bucket_key] = {}

        bucket_counts[bucket_key]["total"] += 1
        if not message.is_read:
            bucket_counts[bucket_key]["unread"] += 1
            if bucket_counts[bucket_key]["oldest"] is None:
                bucket_counts[bucket_key]["oldest"] = message.received_at.isoformat()

        # Track sender counts per bucket
        sender_email = message.from_address.email if message.from_address else "unknown"
        sender_counts[bucket_key][sender_email] = sender_counts[bucket_key].get(sender_email, 0) + 1

        # Categorize by action tags
        if ActionBucket.URGENT in classification.action_buckets:
            if len(urgent) < 10:
                urgent.append(formatted)
        elif ActionBucket.ACTION_REQUIRED in classification.action_buckets:
            if len(action_required) < 15:
                action_required.append(formatted)
        elif ActionBucket.WAITING_ON in classification.action_buckets:
            if len(waiting_on) < 10:
                waiting_on.append(formatted)

    # Build bucket summaries
    bucket_summaries = []
    for bucket_key, counts in bucket_counts.items():
        top_senders = sorted(
            sender_counts[bucket_key].items(),
            key=lambda x: x[1],
            reverse=True,
        )[:5]
        bucket_summaries.append(
            BucketSummaryResponse(
                bucket=bucket_key,
                totalCount=counts["total"],
                unreadCount=counts["unread"],
                oldestUnread=counts["oldest"],
                topSenders=[SenderCount(email=e, count=c) for e, c in top_senders],
            )
        )

    # Generate insights
    insights = []
    if len(urgent) > 0:
        insights.append(f"🔥 You have {len(urgent)} urgent email(s) requiring immediate attention")
    if len(action_required) > 5:
        insights.append(f"📋 {len(action_required)} emails need your response")
    if any(c["unread"] > 10 for c in bucket_counts.values()):
        insights.append("📬 Some buckets are getting full - consider batch processing")

    return DailyBriefResponse(
        date=datetime.now(UTC).strftime("%Y-%m-%d"),
        urgent=urgent,
        actionRequired=action_required,
        waitingOn=waiting_on,
        bucketSummary=bucket_summaries,
        totalUnread=len(messages),
        totalProcessedToday=len(messages),
        insights=insights,
    )


@router.get("/buckets", response_model=list[BucketSummaryResponse])
async def get_all_bucket_summaries(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[BucketSummaryResponse]:
    """Get summary for all buckets."""
    logger.info("Fetching all bucket summaries")

    messages = await graph.get_unread_messages(limit=limit)

    bucket_counts: dict[str, dict[str, Any]] = {}
    sender_counts: dict[str, dict[str, int]] = {}

    # Initialize all buckets
    for bucket in StorageBucket:
        bucket_counts[bucket.value] = {"total": 0, "unread": 0, "oldest": None}
        sender_counts[bucket.value] = {}

    for message in messages:
        classification = await orchestrator.classify(message)
        bucket_key = classification.storage_bucket.value

        bucket_counts[bucket_key]["total"] += 1
        if not message.is_read:
            bucket_counts[bucket_key]["unread"] += 1
            if bucket_counts[bucket_key]["oldest"] is None:
                bucket_counts[bucket_key]["oldest"] = message.received_at.isoformat()

        sender_email = message.from_address.email if message.from_address else "unknown"
        sender_counts[bucket_key][sender_email] = sender_counts[bucket_key].get(sender_email, 0) + 1

    summaries = []
    for bucket_key, counts in bucket_counts.items():
        if counts["total"] > 0:  # Only include buckets with messages
            top_senders = sorted(
                sender_counts[bucket_key].items(),
                key=lambda x: x[1],
                reverse=True,
            )[:5]
            summaries.append(
                BucketSummaryResponse(
                    bucket=bucket_key,
                    totalCount=counts["total"],
                    unreadCount=counts["unread"],
                    oldestUnread=counts["oldest"],
                    topSenders=[SenderCount(email=e, count=c) for e, c in top_senders],
                )
            )

    return summaries


@router.get("/buckets/{bucket}", response_model=BucketSummaryResponse)
async def get_bucket_summary(
    bucket: str,
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    limit: int = Query(default=100, ge=1, le=500),
) -> BucketSummaryResponse:
    """Get summary for a specific bucket."""
    # Validate bucket
    try:
        target_bucket = StorageBucket(bucket)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid bucket: {bucket}")

    logger.info("Fetching bucket summary", bucket=bucket)

    messages = await graph.get_unread_messages(limit=limit)

    total_count = 0
    unread_count = 0
    oldest_unread: str | None = None
    sender_counts: dict[str, int] = {}

    for message in messages:
        classification = await orchestrator.classify(message)
        if classification.storage_bucket == target_bucket:
            total_count += 1
            if not message.is_read:
                unread_count += 1
                if oldest_unread is None:
                    oldest_unread = message.received_at.isoformat()

            sender_email = message.from_address.email if message.from_address else "unknown"
            sender_counts[sender_email] = sender_counts.get(sender_email, 0) + 1

    top_senders = sorted(sender_counts.items(), key=lambda x: x[1], reverse=True)[:5]

    return BucketSummaryResponse(
        bucket=bucket,
        totalCount=total_count,
        unreadCount=unread_count,
        oldestUnread=oldest_unread,
        topSenders=[SenderCount(email=e, count=c) for e, c in top_senders],
    )


@router.get("/unread-counts", response_model=dict[str, int])
async def get_unread_counts(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    limit: int = Query(default=200, ge=1, le=500),
) -> dict[str, int]:
    """Get unread count by bucket."""
    logger.info("Fetching unread counts")

    messages = await graph.get_unread_messages(limit=limit)

    counts: dict[str, int] = {bucket.value: 0 for bucket in StorageBucket}

    for message in messages:
        if not message.is_read:
            classification = await orchestrator.classify(message)
            counts[classification.storage_bucket.value] += 1

    return counts


@router.get("/urgent", response_model=list[ClassifiedMessageResponse])
async def get_urgent_messages(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    limit: int = Query(default=10, ge=1, le=50),
) -> list[ClassifiedMessageResponse]:
    """Get urgent messages."""
    logger.info("Fetching urgent messages", limit=limit)

    messages = await graph.get_unread_messages(limit=100)
    urgent: list[ClassifiedMessageResponse] = []

    for message in messages:
        if len(urgent) >= limit:
            break
        classification = await orchestrator.classify(message)
        if ActionBucket.URGENT in classification.action_buckets:
            urgent.append(_format_classified_message(message, classification))

    return urgent


@router.get("/action-required", response_model=list[ClassifiedMessageResponse])
async def get_action_required_messages(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    limit: int = Query(default=10, ge=1, le=50),
) -> list[ClassifiedMessageResponse]:
    """Get messages requiring action."""
    logger.info("Fetching action required messages", limit=limit)

    messages = await graph.get_unread_messages(limit=100)
    action_required: list[ClassifiedMessageResponse] = []

    for message in messages:
        if len(action_required) >= limit:
            break
        classification = await orchestrator.classify(message)
        if ActionBucket.ACTION_REQUIRED in classification.action_buckets:
            action_required.append(_format_classified_message(message, classification))

    return action_required


@router.get("/waiting-on", response_model=list[ClassifiedMessageResponse])
async def get_waiting_on_messages(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    limit: int = Query(default=10, ge=1, le=50),
) -> list[ClassifiedMessageResponse]:
    """Get messages waiting on external response."""
    logger.info("Fetching waiting-on messages", limit=limit)

    messages = await graph.get_unread_messages(limit=100)
    waiting_on: list[ClassifiedMessageResponse] = []

    for message in messages:
        if len(waiting_on) >= limit:
            break
        classification = await orchestrator.classify(message)
        if ActionBucket.WAITING_ON in classification.action_buckets:
            waiting_on.append(_format_classified_message(message, classification))

    return waiting_on


@router.get("/insights", response_model=list[str])
async def get_insights(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
) -> list[str]:
    """Get email insights and recommendations."""
    logger.info("Generating insights")

    messages = await graph.get_unread_messages(limit=100)

    urgent_count = 0
    action_required_count = 0
    oldest_age_hours = 0.0
    bucket_counts: dict[str, int] = {}

    for message in messages:
        classification = await orchestrator.classify(message)

        if ActionBucket.URGENT in classification.action_buckets:
            urgent_count += 1
        if ActionBucket.ACTION_REQUIRED in classification.action_buckets:
            action_required_count += 1

        bucket_key = classification.storage_bucket.value
        bucket_counts[bucket_key] = bucket_counts.get(bucket_key, 0) + 1

        if message.age_hours > oldest_age_hours:
            oldest_age_hours = message.age_hours

    insights = []

    if urgent_count > 0:
        insights.append(f"🔥 {urgent_count} urgent email(s) need immediate attention")

    if action_required_count > 5:
        insights.append(
            f"📋 {action_required_count} emails require your response - consider batch processing"
        )

    if oldest_age_hours > 48:
        insights.append(f"⏰ Your oldest unread email is {oldest_age_hours:.0f} hours old")

    # Find the busiest bucket
    if bucket_counts:
        busiest = max(bucket_counts.items(), key=lambda x: x[1])
        if busiest[1] > 10:
            insights.append(f"📬 {busiest[0]} has {busiest[1]} messages - might need attention")

    if len(messages) > 50:
        insights.append("📨 Inbox is getting full - consider a triage session")

    if not insights:
        insights.append("✨ Inbox looking good! No urgent items.")

    return insights


@router.get("/weekly", response_model=WeeklySummaryResponse)
async def get_weekly_summary(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
) -> WeeklySummaryResponse:
    """Get weekly email summary.

    Note: Currently based on recent messages. Future: aggregate stored data.
    """
    logger.info("Generating weekly summary")

    messages = await graph.get_unread_messages(limit=200)

    bucket_counts: dict[str, int] = {}
    sender_counts: dict[str, int] = {}
    day_counts: dict[str, int] = {}

    for message in messages:
        classification = await orchestrator.classify(message)

        # Count by bucket
        bucket_key = classification.storage_bucket.value
        bucket_counts[bucket_key] = bucket_counts.get(bucket_key, 0) + 1

        # Count by sender
        sender = message.from_address.email if message.from_address else "unknown"
        sender_counts[sender] = sender_counts.get(sender, 0) + 1

        # Count by day
        day = message.received_at.strftime("%A")
        day_counts[day] = day_counts.get(day, 0) + 1

    # Find busiest day
    busiest_day = "Monday"
    if day_counts:
        busiest_day = max(day_counts.items(), key=lambda x: x[1])[0]

    # Top senders
    top_senders = sorted(sender_counts.items(), key=lambda x: x[1], reverse=True)[:10]

    return WeeklySummaryResponse(
        totalProcessed=len(messages),
        byBucket=bucket_counts,
        topSenders=[SenderCount(email=e, count=c) for e, c in top_senders],
        busiestDay=busiest_day,
        averageDailyCount=len(messages) / 7.0,
    )


# =============================================================================
# Legacy endpoint (keep for backwards compatibility)
# =============================================================================


@router.get("", response_model=DailyBriefResponse)
async def get_daily_brief_legacy(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    limit: int = Query(default=50, ge=1, le=200),
) -> DailyBriefResponse:
    """Legacy endpoint - redirects to /today."""
    return await get_today_brief(graph, orchestrator, limit)


# =============================================================================
# Date-specific endpoint (must be LAST due to path param matching)
# =============================================================================


@router.get("/{date}", response_model=DailyBriefResponse)
async def get_brief_for_date(
    date: str,
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    limit: int = Query(default=50, ge=1, le=200),
) -> DailyBriefResponse:
    """Get brief for a specific date.

    Note: Currently returns the same as today's brief as
    historical data requires message storage.
    """
    # For now, return today's brief with the requested date
    # Future: query stored classifications for the date
    brief = await get_today_brief(graph, orchestrator, limit)
    brief.date = date
    return brief
