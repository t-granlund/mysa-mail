"""Daily Brief Service for email intelligence.

This module provides a comprehensive daily brief that summarizes
email activity, highlights items requiring attention, and provides
actionable recommendations.

Example:
    >>> from mysa_mail.services.brief_service import BriefService
    >>> service = BriefService(graph_client, orchestrator)
    >>> brief = await service.generate_daily_brief()
    >>> print(f"Action required: {len(brief.action_required)} items")
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any
from uuid import UUID

from pydantic import BaseModel, Field

from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.classification import ClassificationResult
from mysa_mail.models.email import EmailMessage
from mysa_mail.models.subscription import SubscriptionCard, SubscriptionStatus
from mysa_mail.rules.change_set import ChangeSet
from mysa_mail.utils.logging import get_logger

if TYPE_CHECKING:
    from mysa_mail.classifiers.orchestrator import ClassificationOrchestrator
    from mysa_mail.services.graph_client import GraphClient
    from mysa_mail.workflows.approval import ApprovalWorkflow
    from mysa_mail.workflows.subscription_manager import SubscriptionManager

logger = get_logger(__name__)


# =============================================================================
# Data Models
# =============================================================================


class EmailSummary(BaseModel):
    """Summary of a single email for the brief.

    Attributes:
        message_id: Microsoft Graph message ID.
        subject: Email subject line.
        sender_name: Sender display name.
        sender_email: Sender email address.
        sender_domain: Sender domain.
        received_at: When the email was received.
        age_hours: Hours since received.
        preview: Body preview (first ~200 chars).
        storage_bucket: Assigned storage bucket.
        action_buckets: Assigned action tags.
        confidence: Classification confidence.
        reason: Primary classification reason.
        is_read: Whether the email has been read.
        has_attachments: Whether the email has attachments.
        importance: Email importance level.
    """

    message_id: str
    subject: str
    sender_name: str
    sender_email: str
    sender_domain: str
    received_at: datetime
    age_hours: float
    preview: str = ""
    storage_bucket: str
    action_buckets: list[str] = Field(default_factory=list)
    confidence: float = 1.0
    reason: str = ""
    is_read: bool = False
    has_attachments: bool = False
    importance: str = "normal"

    @classmethod
    def from_message_and_classification(
        cls,
        message: EmailMessage,
        classification: ClassificationResult,
    ) -> "EmailSummary":
        """Create summary from message and classification.

        Args:
            message: The email message.
            classification: Classification result for the message.

        Returns:
            EmailSummary instance.
        """
        return cls(
            message_id=message.id,
            subject=message.subject,
            sender_name=message.from_address.name or "" if message.from_address else "",
            sender_email=message.from_address.email if message.from_address else "",
            sender_domain=message.sender_domain or "",
            received_at=message.received_at,
            age_hours=message.age_hours,
            preview=message.body_preview[:200] if message.body_preview else "",
            storage_bucket=classification.storage_bucket.value,
            action_buckets=[ab.value for ab in classification.action_buckets],
            confidence=classification.confidence,
            reason=classification.primary_reason.display_name if classification.primary_reason else "",
            is_read=message.is_read,
            has_attachments=message.has_attachments,
            importance=message.importance,
        )


class BucketUpdate(BaseModel):
    """Update count for a storage bucket."""

    bucket: str
    bucket_display: str
    count: int
    unread_count: int


class SubscriptionRecommendation(BaseModel):
    """Subscription with recommendation for action."""

    card_id: str
    sender_email: str
    display_name: str
    message_count: int
    unread_count: int
    read_rate: float
    engagement_score: float
    recommendation: str  # "keep", "unsubscribe", "review"
    reason: str


class DailyBrief(BaseModel):
    """Comprehensive daily email brief.

    This is the primary output of the brief service, containing
    all relevant email intelligence for the day.

    Attributes:
        date: Date of the brief.
        generated_at: When the brief was generated.
        action_required: Emails requiring explicit action (max 15).
        urgent: Urgent/time-sensitive emails (max 10).
        waiting_on: Emails waiting for external response (max 10).
        bucket_updates: Count of new emails per bucket.
        pending_approvals: Change sets awaiting approval.
        subscription_recommendations: Subscriptions needing decisions.
        automation_review: Automated emails needing review.
        stats: Summary statistics.
    """

    date: datetime = Field(default_factory=lambda: datetime.now(UTC))
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    # Priority items
    action_required: list[EmailSummary] = Field(
        default_factory=list,
        max_length=15,
        description="Emails requiring explicit action",
    )
    urgent: list[EmailSummary] = Field(
        default_factory=list,
        max_length=10,
        description="Urgent/time-sensitive emails",
    )
    waiting_on: list[EmailSummary] = Field(
        default_factory=list,
        max_length=10,
        description="Emails awaiting external response",
    )

    # Bucket summary
    bucket_updates: dict[str, BucketUpdate] = Field(
        default_factory=dict,
        description="New email counts per bucket",
    )

    # Workflow items
    pending_approvals: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Change sets awaiting approval",
    )

    # Recommendations
    subscription_recommendations: list[SubscriptionRecommendation] = Field(
        default_factory=list,
        description="Subscriptions needing decisions",
    )

    # Review queues
    automation_review: list[EmailSummary] = Field(
        default_factory=list,
        description="Automated emails needing review",
    )

    # Statistics
    stats: dict[str, Any] = Field(
        default_factory=dict,
        description="Summary statistics",
    )

    @property
    def total_needs_attention(self) -> int:
        """Total items needing attention."""
        return (
            len(self.action_required)
            + len(self.urgent)
            + len(self.pending_approvals)
        )

    @property
    def has_urgent_items(self) -> bool:
        """Check if there are urgent items."""
        return len(self.urgent) > 0


# =============================================================================
# Brief Service
# =============================================================================


class BriefService:
    """Service for generating comprehensive daily briefs.

    Aggregates data from multiple sources to create an actionable
    daily summary of email activity.

    Attributes:
        graph_client: Microsoft Graph client for email access.
        orchestrator: Classification orchestrator.
        subscription_manager: Optional subscription manager.
        approval_workflow: Optional approval workflow.
    """

    # Limits for each section
    MAX_ACTION_REQUIRED = 15
    MAX_URGENT = 10
    MAX_WAITING_ON = 10
    MAX_AUTOMATION_REVIEW = 10
    MAX_SUBSCRIPTION_RECOMMENDATIONS = 10

    def __init__(
        self,
        graph_client: "GraphClient",
        orchestrator: "ClassificationOrchestrator",
        subscription_manager: "SubscriptionManager | None" = None,
        approval_workflow: "ApprovalWorkflow | None" = None,
    ) -> None:
        """Initialize brief service.

        Args:
            graph_client: Microsoft Graph client.
            orchestrator: Classification orchestrator.
            subscription_manager: Optional subscription manager.
            approval_workflow: Optional approval workflow.
        """
        self.graph_client = graph_client
        self.orchestrator = orchestrator
        self.subscription_manager = subscription_manager
        self.approval_workflow = approval_workflow

    async def generate_daily_brief(
        self,
        lookback_hours: int = 24,
        max_messages: int = 100,
    ) -> DailyBrief:
        """Generate a comprehensive daily brief.

        Args:
            lookback_hours: Hours to look back for emails.
            max_messages: Maximum messages to process.

        Returns:
            DailyBrief with all sections populated.
        """
        logger.info(
            "Generating daily brief",
            lookback_hours=lookback_hours,
            max_messages=max_messages,
        )

        brief = DailyBrief()

        # Fetch and classify messages
        messages = await self.graph_client.get_unread_messages(limit=max_messages)
        logger.debug("Fetched messages for brief", count=len(messages))

        # Classify and categorize
        action_required: list[EmailSummary] = []
        urgent: list[EmailSummary] = []
        waiting_on: list[EmailSummary] = []
        automation_review: list[EmailSummary] = []
        bucket_counts: dict[str, dict[str, int]] = {}

        for message in messages:
            classification = await self.orchestrator.classify(message)
            summary = EmailSummary.from_message_and_classification(message, classification)

            # Track bucket counts
            bucket_key = classification.storage_bucket.value
            if bucket_key not in bucket_counts:
                bucket_counts[bucket_key] = {
                    "count": 0,
                    "unread": 0,
                    "display": classification.storage_bucket.display_name,
                }
            bucket_counts[bucket_key]["count"] += 1
            if not message.is_read:
                bucket_counts[bucket_key]["unread"] += 1

            # Categorize by action bucket
            if ActionBucket.URGENT in classification.action_buckets:
                if len(urgent) < self.MAX_URGENT:
                    urgent.append(summary)
            elif ActionBucket.ACTION_REQUIRED in classification.action_buckets:
                if len(action_required) < self.MAX_ACTION_REQUIRED:
                    action_required.append(summary)
            elif ActionBucket.WAITING_ON in classification.action_buckets:
                if len(waiting_on) < self.MAX_WAITING_ON:
                    waiting_on.append(summary)

            # Track automation emails needing review
            if classification.storage_bucket == StorageBucket.AUTOMATIONS_NEEDS_REVIEW:
                if len(automation_review) < self.MAX_AUTOMATION_REVIEW:
                    automation_review.append(summary)

        # Sort by priority (age + importance)
        def priority_sort(s: EmailSummary) -> tuple[int, float]:
            importance_score = 0 if s.importance == "high" else 1
            return (importance_score, -s.age_hours)  # Older first within importance

        brief.action_required = sorted(action_required, key=priority_sort)
        brief.urgent = sorted(urgent, key=priority_sort)
        brief.waiting_on = sorted(waiting_on, key=priority_sort)
        brief.automation_review = sorted(automation_review, key=priority_sort)

        # Build bucket updates
        brief.bucket_updates = {
            key: BucketUpdate(
                bucket=key,
                bucket_display=data["display"],
                count=data["count"],
                unread_count=data["unread"],
            )
            for key, data in bucket_counts.items()
        }

        # Get pending approvals
        if self.approval_workflow:
            pending = await self.approval_workflow.get_pending_approvals()
            brief.pending_approvals = [
                {
                    "id": str(p.id),
                    "action": p.action.value,
                    "target": p.target_description,
                    "requested_at": p.requested_at.isoformat(),
                    "expires_at": p.expires_at.isoformat(),
                }
                for p in pending[:10]
            ]

        # Get subscription recommendations
        if self.subscription_manager:
            brief.subscription_recommendations = await self._get_subscription_recommendations()

        # Calculate stats
        brief.stats = {
            "total_unread": len(messages),
            "action_required_count": len(brief.action_required),
            "urgent_count": len(brief.urgent),
            "pending_approvals_count": len(brief.pending_approvals),
            "buckets_with_updates": len(brief.bucket_updates),
            "oldest_unread_hours": max((m.age_hours for m in messages), default=0),
            "subscription_decisions_needed": len(brief.subscription_recommendations),
        }

        logger.info(
            "Daily brief generated",
            action_required=len(brief.action_required),
            urgent=len(brief.urgent),
            total_unread=brief.stats["total_unread"],
        )

        return brief

    async def _get_subscription_recommendations(
        self,
    ) -> list[SubscriptionRecommendation]:
        """Generate subscription recommendations.

        Returns:
            List of subscriptions with recommendations.
        """
        if not self.subscription_manager:
            return []

        recommendations: list[SubscriptionRecommendation] = []

        # Get pending review subscriptions
        pending = await self.subscription_manager.get_pending_review()
        for card in pending[: self.MAX_SUBSCRIPTION_RECOMMENDATIONS]:
            rec = self._analyze_subscription(card)
            recommendations.append(rec)

        # Get low engagement subscriptions (suggest unsubscribe)
        low_engagement = await self.subscription_manager.get_low_engagement(threshold=20.0)
        for card in low_engagement:
            if card.status == SubscriptionStatus.KEPT:
                if len(recommendations) >= self.MAX_SUBSCRIPTION_RECOMMENDATIONS:
                    break
                rec = self._analyze_subscription(card)
                rec.recommendation = "unsubscribe"
                rec.reason = "Low engagement - you rarely read these emails"
                recommendations.append(rec)

        return recommendations

    def _analyze_subscription(self, card: SubscriptionCard) -> SubscriptionRecommendation:
        """Analyze a subscription and generate recommendation.

        Args:
            card: Subscription card to analyze.

        Returns:
            SubscriptionRecommendation with analysis.
        """
        # Determine recommendation
        if card.read_rate >= 80:
            recommendation = "keep"
            reason = f"High engagement - {card.read_rate:.0f}% read rate"
        elif card.read_rate >= 40:
            recommendation = "review"
            reason = f"Moderate engagement - {card.read_rate:.0f}% read rate"
        elif card.message_count >= 5 and card.read_rate < 20:
            recommendation = "unsubscribe"
            reason = f"Low engagement - only {card.read_rate:.0f}% read over {card.message_count} emails"
        else:
            recommendation = "review"
            reason = "Not enough data yet - needs more emails to assess"

        return SubscriptionRecommendation(
            card_id=str(card.id),
            sender_email=card.sender_email,
            display_name=card.effective_display_name,
            message_count=card.message_count,
            unread_count=card.unread_count,
            read_rate=card.read_rate,
            engagement_score=card.engagement_score,
            recommendation=recommendation,
            reason=reason,
        )

    async def get_action_items_only(self, limit: int = 20) -> list[EmailSummary]:
        """Quick method to get only action items.

        Args:
            limit: Maximum items to return.

        Returns:
            List of action items (urgent + action_required).
        """
        messages = await self.graph_client.get_unread_messages(limit=limit * 2)

        action_items: list[EmailSummary] = []
        for message in messages:
            classification = await self.orchestrator.classify(message)

            if (
                ActionBucket.URGENT in classification.action_buckets
                or ActionBucket.ACTION_REQUIRED in classification.action_buckets
            ):
                summary = EmailSummary.from_message_and_classification(
                    message, classification
                )
                action_items.append(summary)

                if len(action_items) >= limit:
                    break

        return action_items

    async def get_bucket_summary(self) -> dict[str, BucketUpdate]:
        """Get just the bucket summary without full brief.

        Returns:
            Dictionary of bucket updates.
        """
        messages = await self.graph_client.get_unread_messages(limit=200)
        bucket_counts: dict[str, dict[str, Any]] = {}

        for message in messages:
            classification = await self.orchestrator.classify(message)
            bucket_key = classification.storage_bucket.value

            if bucket_key not in bucket_counts:
                bucket_counts[bucket_key] = {
                    "count": 0,
                    "unread": 0,
                    "display": classification.storage_bucket.display_name,
                }
            bucket_counts[bucket_key]["count"] += 1
            if not message.is_read:
                bucket_counts[bucket_key]["unread"] += 1

        return {
            key: BucketUpdate(
                bucket=key,
                bucket_display=data["display"],
                count=data["count"],
                unread_count=data["unread"],
            )
            for key, data in bucket_counts.items()
        }

    async def generate_full_brief(
        self,
        lookback_hours: int = 24,
        max_messages: int = 100,
        include_groups: bool = True,
        propose_rules: bool = True,
    ) -> "MysaMailOutput":
        """Generate a comprehensive brief in MysaMailOutput format.

        This is the enhanced version that produces the full output contract
        with all sections, suitable for API responses or rich display.

        Args:
            lookback_hours: Hours to look back for emails.
            max_messages: Maximum messages to process.
            include_groups: Include M365 Group conversations.
            propose_rules: Include rule proposals for optimization.

        Returns:
            Complete MysaMailOutput with all sections populated.
        """
        from mysa_mail.services.output_formatter import (
            MysaMailOutput,
            OutputFormatter,
            ActionItem,
            ActionPriority,
            Summary,
            SubscriptionRecommendation as SubRec,
            AutomationSummary,
            ApprovalItem,
        )
        from mysa_mail.storage.inbox_index import InboxIndexService
        from mysa_mail.rules.change_set import RuleProposal, MatchingCriteria
        from collections import defaultdict

        formatter = OutputFormatter()
        formatter.start_timing()

        logger.info(
            "Generating full brief",
            lookback_hours=lookback_hours,
            max_messages=max_messages,
            include_groups=include_groups,
        )

        # Fetch messages from inbox
        messages = await self.graph_client.get_unread_messages(limit=max_messages)

        # Also fetch from groups if enabled
        group_messages: list[dict[str, Any]] = []
        if include_groups:
            try:
                groups = await self.graph_client.get_my_groups(limit=10)
                for group in groups[:5]:  # Limit to top 5 groups
                    try:
                        convos = await self.graph_client.get_group_conversations(
                            group.id, limit=10
                        )
                        for conv in convos:
                            group_messages.append({
                                "group_id": group.id,
                                "group_name": group.display_name,
                                "topic": conv.topic,
                                "preview": conv.preview,
                                "last_delivered": conv.last_delivered_at,
                                "senders": conv.unique_senders,
                            })
                    except Exception as e:
                        logger.warning(
                            "Failed to fetch group conversations",
                            group_id=group.id,
                            error=str(e),
                        )
            except Exception as e:
                logger.warning("Failed to fetch groups", error=str(e))

        # Initialize inbox index for analytics
        try:
            user = await self.graph_client.get_me()
            user_email = user.get("mail") or user.get("userPrincipalName")
            inbox_index = InboxIndexService(user_email=user_email)
        except Exception:
            inbox_index = InboxIndexService()

        # Classify all messages and build indexes
        classifications: list[ClassificationResult] = []
        action_items: list[ActionItem] = []
        bucket_counts: dict[str, int] = defaultdict(int)
        sender_counts: dict[str, int] = defaultdict(int)
        automation_senders: dict[str, int] = defaultdict(int)
        urgent_count = 0
        action_count = 0
        waiting_count = 0
        fyi_count = 0
        unread_count = 0
        automation_low = 0
        automation_review = 0

        for message in messages:
            # Classify
            classification = await self.orchestrator.classify(message)
            classifications.append(classification)

            # Index for analytics
            try:
                await inbox_index.index_message(message)
            except Exception:
                pass

            # Track statistics
            bucket_counts[classification.storage_bucket.display_name] += 1
            if message.from_address:
                sender_counts[message.from_address.email] += 1

            if not message.is_read:
                unread_count += 1

            # Track action types
            if ActionBucket.URGENT in classification.action_buckets:
                urgent_count += 1
            if ActionBucket.ACTION_REQUIRED in classification.action_buckets:
                action_count += 1
            if ActionBucket.WAITING_ON in classification.action_buckets:
                waiting_count += 1
            if ActionBucket.FYI in classification.action_buckets:
                fyi_count += 1

            # Track automations
            if classification.storage_bucket == StorageBucket.AUTOMATIONS_LOW_PRIORITY:
                automation_low += 1
                if message.from_address:
                    automation_senders[message.from_address.email] += 1
            elif classification.storage_bucket == StorageBucket.AUTOMATIONS_NEEDS_REVIEW:
                automation_review += 1
                if message.from_address:
                    automation_senders[message.from_address.email] += 1

            # Build action items (check if urgent or action_required in action_buckets)
            has_action = (
                ActionBucket.URGENT in classification.action_buckets
                or ActionBucket.ACTION_REQUIRED in classification.action_buckets
                or ActionBucket.DELEGATE in classification.action_buckets
            )
            if has_action:
                priority = self._determine_priority(classification)
                action_items.append(
                    ActionItem(
                        message_id=message.id,
                        priority=priority,
                        title=message.subject or "(no subject)",
                        description=message.body_preview[:200] if message.body_preview else "",
                        sender=message.from_address.email if message.from_address else "unknown",
                        sender_name=message.from_address.name if message.from_address else None,
                        received_at=message.received_at,
                        action_type=self._determine_action_type(classification),
                        bucket=classification.storage_bucket.value,
                        tags=[ab.value for ab in classification.action_buckets],
                        web_link=message.web_link,
                    )
                )

        # Sort action items by priority
        action_items.sort(
            key=lambda a: (list(ActionPriority).index(a.priority), -a.age_hours)
        )

        # Get owed replies and waiting on from inbox index
        owed_replies = await inbox_index.get_owed_replies()
        waiting_on = await inbox_index.get_waiting_on()

        # Build summary
        top_senders = sorted(
            [{"email": k, "count": v} for k, v in sender_counts.items()],
            key=lambda x: x["count"],
            reverse=True,
        )[:10]

        summary = Summary(
            total_messages=len(messages),
            unread_count=unread_count,
            action_required_count=action_count,
            urgent_count=urgent_count,
            waiting_on_count=waiting_count + len(waiting_on),
            fyi_count=fyi_count,
            automation_count=automation_low + automation_review,
            automations_needing_review=automation_review,
            top_senders=top_senders,
            bucket_distribution=dict(bucket_counts),
        )

        # Get subscription recommendations
        subscription_recs: list[SubRec] = []
        if self.subscription_manager:
            pending = await self.subscription_manager.get_pending_review()
            for card in pending[:10]:
                subscription_recs.append(
                    SubRec(
                        sender_email=card.sender_email,
                        sender_domain=card.sender_domain,
                        display_name=card.effective_display_name,
                        message_count_30d=card.messages_30d,
                        engagement_score=card.engagement_score,
                        suggested_action=card.suggested_action,
                        action_reason=card.action_reason,
                        unsubscribe_url=card.unsubscribe_url,
                        is_business_critical=card.is_business_critical,
                        risk_notes=card.risk_notes,
                        sample_subjects=card.sample_subjects[:5],
                    )
                )

        # Build automation summary
        automation_summary = AutomationSummary(
            total_count=automation_low + automation_review,
            by_sender=dict(automation_senders),
            low_priority_count=automation_low,
            needs_review_count=automation_review,
        )

        # Get pending approvals
        approval_items: list[ApprovalItem] = []
        if self.approval_workflow:
            pending_approvals = await self.approval_workflow.get_pending_approvals()
            for approval in pending_approvals[:10]:
                approval_items.append(
                    ApprovalItem(
                        id=approval.id,
                        item_type=approval.action.value,
                        title=approval.target_description,
                        description=f"Requested by {approval.requested_by}",
                        risk_level=getattr(approval, "risk_level", "low"),
                        created_at=approval.requested_at,
                        expires_at=approval.expires_at,
                    )
                )

        # Generate rule proposals if enabled
        proposed_changes: list[dict[str, Any]] = []
        if propose_rules:
            # Suggest rules based on patterns
            mailing_lists = await inbox_index.get_mailing_lists()
            for ml in mailing_lists[:3]:
                if ml.message_count_30d >= 10 and ml.reply_rate < 0.1:
                    proposal = RuleProposal(
                        name=f"Auto-archive {ml.sender_domain}",
                        description=f"Archive emails from {ml.sender_email} (low engagement)",
                        matching_criteria=MatchingCriteria(
                            sender_email=ml.sender_email,
                        ),
                        destination_bucket=StorageBucket.ARCHIVE.value,
                        source="ai_suggested",
                        confidence=0.8,
                    )
                    proposed_changes.append(proposal.get_summary())

        # Build final output
        output = MysaMailOutput(
            what_i_found=summary,
            action_queue=action_items[:15],  # Max 15 for daily brief
            subscriptions=subscription_recs,
            subscription_summary={
                "total": len(subscription_recs),
                "to_unsubscribe": sum(
                    1 for s in subscription_recs
                    if s.suggested_action.value == "unsubscribe"
                ),
                "to_keep": sum(
                    1 for s in subscription_recs
                    if s.suggested_action.value == "keep"
                ),
            },
            automations=automation_summary,
            proposed_changes=proposed_changes,
            approvals_needed=approval_items,
            operation="full_brief",
            duration_seconds=formatter.get_duration(),
            messages_analyzed=len(messages),
        )

        logger.info(
            "Full brief generated",
            messages=len(messages),
            action_items=len(action_items),
            duration=formatter.get_duration(),
        )

        return output

    def _determine_priority(self, classification: ClassificationResult) -> "ActionPriority":
        """Determine priority level for an action item."""
        from mysa_mail.services.output_formatter import ActionPriority

        if ActionBucket.URGENT in classification.action_buckets:
            return ActionPriority.CRITICAL
        elif ActionBucket.ACTION_REQUIRED in classification.action_buckets:
            return ActionPriority.HIGH
        elif ActionBucket.DELEGATE in classification.action_buckets:
            return ActionPriority.MEDIUM
        elif ActionBucket.FYI in classification.action_buckets:
            return ActionPriority.INFO
        else:
            return ActionPriority.LOW

    def _determine_action_type(self, classification: ClassificationResult) -> str:
        """Determine action type for an action item."""
        if ActionBucket.DELEGATE in classification.action_buckets:
            return "delegate"
        elif ActionBucket.WAITING_ON in classification.action_buckets:
            return "follow_up"
        elif ActionBucket.READ_LATER in classification.action_buckets:
            return "read"
        else:
            return "respond"
