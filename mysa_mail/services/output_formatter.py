"""Output Contract - Structured Responses for Mysa Mail.

This module defines the output contract for Mysa Mail operations,
producing structured responses that can be rendered in CLI, API, or UI.

Example:
    >>> from mysa_mail.services.output_formatter import MysaMailOutput, OutputFormatter
    >>> formatter = OutputFormatter()
    >>> output = await formatter.format_scan_results(
    ...     messages=messages,
    ...     classifications=results,
    ...     subscriptions=cards,
    ... )
    >>> print(output.to_json())
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum, auto
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.classification import ClassificationResult
from mysa_mail.models.email import EmailMessage
from mysa_mail.models.subscription import (
    SubscriptionCard,
    SuggestedAction,
)
from mysa_mail.rules.change_set import ChangeSet, RuleProposal
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


# =============================================================================
# Summary Models
# =============================================================================


class ActionPriority(StrEnum):
    """Priority levels for action items."""

    CRITICAL = "critical"  # Needs immediate attention
    HIGH = "high"  # Important, today
    MEDIUM = "medium"  # This week
    LOW = "low"  # When convenient
    INFO = "info"  # FYI only


class ActionItem(BaseModel):
    """A single action item from email analysis.
    
    Represents something the user needs to do or decide on.
    
    Attributes:
        id: Unique identifier.
        message_id: Related email message ID.
        priority: Priority level.
        title: Short action title.
        description: Detailed description.
        sender: Who the email is from.
        received_at: When the email was received.
        due_by: Suggested deadline if detected.
        action_type: Type of action needed.
        bucket: Classification bucket.
    """

    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    message_id: str
    priority: ActionPriority
    title: str
    description: str = ""
    sender: str
    sender_name: str | None = None
    received_at: datetime
    due_by: datetime | None = None
    action_type: str = "respond"  # respond, review, decide, delegate, etc.
    bucket: str
    tags: list[str] = Field(default_factory=list)
    web_link: str | None = None

    @property
    def age_hours(self) -> float:
        """Hours since message was received."""
        delta = datetime.now(UTC) - self.received_at.replace(tzinfo=UTC)
        return delta.total_seconds() / 3600

    @property
    def is_overdue(self) -> bool:
        """Check if action is past due."""
        if not self.due_by:
            return False
        return datetime.now(UTC) > self.due_by.replace(tzinfo=UTC)


class Summary(BaseModel):
    """High-level summary of what was found.
    
    Attributes:
        total_messages: Total messages analyzed.
        unread_count: Number of unread messages.
        action_required_count: Messages needing action.
        urgent_count: Urgent messages.
        new_subscriptions: New subscriptions detected.
        automation_count: Automated messages.
        top_senders: Most active senders.
        bucket_distribution: Count by storage bucket.
    """

    model_config = ConfigDict(frozen=True)

    # Counts
    total_messages: int = 0
    unread_count: int = 0
    action_required_count: int = 0
    urgent_count: int = 0
    waiting_on_count: int = 0
    delegated_count: int = 0
    fyi_count: int = 0

    # Subscriptions
    subscription_count: int = 0
    new_subscriptions: int = 0
    recommended_unsubscribes: int = 0

    # Automations
    automation_count: int = 0
    automations_needing_review: int = 0

    # Distribution
    top_senders: list[dict[str, Any]] = Field(default_factory=list)
    bucket_distribution: dict[str, int] = Field(default_factory=dict)

    # Time analysis
    oldest_action_item_hours: float | None = None
    analysis_timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class SubscriptionRecommendation(BaseModel):
    """Recommendation for a subscription.
    
    Wraps a SubscriptionCard with additional context for output.
    """

    model_config = ConfigDict(frozen=True)

    sender_email: str
    sender_domain: str
    display_name: str
    message_count_30d: int = 0
    engagement_score: float = 0.0
    suggested_action: SuggestedAction
    action_reason: str = ""
    unsubscribe_url: str | None = None
    is_business_critical: bool = False
    risk_notes: str = ""
    sample_subjects: list[str] = Field(default_factory=list)


class AutomationSummary(BaseModel):
    """Summary of automation emails.
    
    Attributes:
        total_count: Total automation messages.
        by_sender: Breakdown by sender.
        low_priority_count: Auto-archived automations.
        needs_review_count: Automations needing review.
        recommended_rules: Suggested rules for automations.
    """

    model_config = ConfigDict(frozen=True)

    total_count: int = 0
    by_sender: dict[str, int] = Field(default_factory=dict)
    low_priority_count: int = 0
    needs_review_count: int = 0
    recommended_rules: list[str] = Field(default_factory=list)


class ApprovalItem(BaseModel):
    """An item requiring user approval.
    
    Attributes:
        id: Unique identifier.
        item_type: Type of approval needed.
        title: Short title.
        description: What needs approval.
        impact: Estimated impact.
        risk_level: Risk assessment.
        expires_at: When approval request expires.
    """

    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    item_type: str  # rule, unsubscribe, batch_action, etc.
    title: str
    description: str = ""
    impact: str = ""
    risk_level: str = "low"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


# =============================================================================
# Main Output Contract
# =============================================================================


class MysaMailOutput(BaseModel):
    """Complete output contract for Mysa Mail operations.
    
    This is the primary response structure that contains all information
    from an Mysa Mail analysis or operation.
    
    Attributes:
        what_i_found: High-level summary of analysis.
        action_queue: Ranked list of action items.
        subscriptions: Subscription recommendations.
        automations: Automation analysis.
        proposed_changes: Proposed rule changes.
        approvals_needed: Items needing approval.
        metadata: Additional operation metadata.
    """

    model_config = ConfigDict(frozen=True)

    # Core output
    what_i_found: Summary
    action_queue: list[ActionItem] = Field(default_factory=list)

    # Subscriptions
    subscriptions: list[SubscriptionRecommendation] = Field(default_factory=list)
    subscription_summary: dict[str, int] = Field(default_factory=dict)

    # Automations
    automations: AutomationSummary = Field(
        default_factory=lambda: AutomationSummary()
    )

    # Proposed changes
    proposed_changes: list[dict[str, Any]] = Field(default_factory=list)

    # Approvals
    approvals_needed: list[ApprovalItem] = Field(default_factory=list)

    # Metadata
    operation: str = "scan"  # scan, brief, classify, etc.
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    duration_seconds: float = 0.0
    messages_analyzed: int = 0

    @property
    def has_urgent_items(self) -> bool:
        """Check if there are urgent action items."""
        return any(a.priority == ActionPriority.CRITICAL for a in self.action_queue)

    @property
    def total_action_items(self) -> int:
        """Total number of action items."""
        return len(self.action_queue)

    @property
    def pending_approvals(self) -> int:
        """Number of pending approvals."""
        return len(self.approvals_needed)

    def get_top_actions(self, limit: int = 10) -> list[ActionItem]:
        """Get top N action items by priority."""
        return sorted(
            self.action_queue,
            key=lambda a: (a.priority.value, a.received_at),
        )[:limit]

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return self.model_dump(mode="json")

    def to_json(self) -> str:
        """Convert to JSON string."""
        return self.model_dump_json(indent=2)

    def to_markdown(self) -> str:
        """Format output as Markdown for display."""
        lines = []
        lines.append("# 📧 Mysa Mail Report")
        lines.append(f"*Generated: {self.timestamp.strftime('%Y-%m-%d %H:%M UTC')}*\n")

        # Summary
        s = self.what_i_found
        lines.append("## 📊 Summary")
        lines.append(f"- **Total Messages:** {s.total_messages}")
        lines.append(f"- **Unread:** {s.unread_count}")
        lines.append(f"- **Action Required:** {s.action_required_count}")
        lines.append(f"- **Urgent:** {s.urgent_count}")
        lines.append("")

        # Action Queue
        if self.action_queue:
            lines.append("## 🎯 Action Queue")
            for item in self.get_top_actions(15):
                icon = {
                    ActionPriority.CRITICAL: "🔥",
                    ActionPriority.HIGH: "⚡",
                    ActionPriority.MEDIUM: "📌",
                    ActionPriority.LOW: "📝",
                    ActionPriority.INFO: "ℹ️",
                }.get(item.priority, "📧")
                lines.append(f"- {icon} **{item.title}**")
                lines.append(f"  - From: {item.sender}")
                lines.append(f"  - Age: {item.age_hours:.1f}h")
            lines.append("")

        # Subscriptions
        if self.subscriptions:
            lines.append("## 📰 Subscriptions to Review")
            for sub in self.subscriptions[:10]:
                lines.append(f"- **{sub.display_name or sub.sender_email}**")
                lines.append(f"  - {sub.message_count_30d} messages/month")
                lines.append(f"  - Suggested: {sub.suggested_action.display_name}")
            lines.append("")

        # Approvals Needed
        if self.approvals_needed:
            lines.append("## ⚠️ Approvals Needed")
            for approval in self.approvals_needed:
                lines.append(f"- **{approval.title}**")
                lines.append(f"  - {approval.description}")
            lines.append("")

        return "\n".join(lines)


# =============================================================================
# Output Formatter Service
# =============================================================================


class OutputFormatter:
    """Service for formatting Mysa Mail outputs.
    
    Transforms raw classification and analysis results into
    the structured MysaMailOutput contract.
    """

    def __init__(self) -> None:
        self._start_time: datetime | None = None

    def start_timing(self) -> None:
        """Start timing an operation."""
        self._start_time = datetime.now(UTC)

    def get_duration(self) -> float:
        """Get duration since start_timing was called."""
        if not self._start_time:
            return 0.0
        return (datetime.now(UTC) - self._start_time).total_seconds()

    async def format_scan_results(
        self,
        messages: list[EmailMessage],
        classifications: list[ClassificationResult],
        subscriptions: list[SubscriptionCard] | None = None,
        proposed_rules: list[RuleProposal] | None = None,
        pending_approvals: list[Any] | None = None,
    ) -> MysaMailOutput:
        """Format complete scan results into output contract.
        
        Args:
            messages: Analyzed email messages.
            classifications: Classification results.
            subscriptions: Detected subscription cards.
            proposed_rules: Proposed automation rules.
            pending_approvals: Items awaiting approval.
            
        Returns:
            Complete MysaMailOutput.
        """
        # Build summary
        summary = self._build_summary(messages, classifications)

        # Build action queue
        action_queue = self._build_action_queue(messages, classifications)

        # Build subscription recommendations
        subscription_recs = []
        if subscriptions:
            for card in subscriptions:
                subscription_recs.append(
                    SubscriptionRecommendation(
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
            # Sort by message count (highest first)
            subscription_recs.sort(key=lambda s: s.message_count_30d, reverse=True)

        # Build automation summary
        automation_summary = self._build_automation_summary(messages, classifications)

        # Build proposed changes
        proposed_changes = []
        if proposed_rules:
            for rule in proposed_rules:
                proposed_changes.append(rule.get_summary())

        # Build approval items
        approval_items = []
        if pending_approvals:
            for approval in pending_approvals:
                approval_items.append(
                    ApprovalItem(
                        item_type=getattr(approval, "type", "unknown"),
                        title=getattr(approval, "title", "Pending Approval"),
                        description=getattr(approval, "description", ""),
                        risk_level=getattr(approval, "risk_level", "low"),
                    )
                )

        return MysaMailOutput(
            what_i_found=summary,
            action_queue=action_queue,
            subscriptions=subscription_recs,
            subscription_summary={
                "total": len(subscriptions) if subscriptions else 0,
                "to_unsubscribe": sum(
                    1 for s in subscription_recs
                    if s.suggested_action == SuggestedAction.UNSUBSCRIBE
                ),
                "to_keep": sum(
                    1 for s in subscription_recs
                    if s.suggested_action == SuggestedAction.KEEP
                ),
            },
            automations=automation_summary,
            proposed_changes=proposed_changes,
            approvals_needed=approval_items,
            operation="scan",
            duration_seconds=self.get_duration(),
            messages_analyzed=len(messages),
        )

    def _build_summary(
        self,
        messages: list[EmailMessage],
        classifications: list[ClassificationResult],
    ) -> Summary:
        """Build summary from messages and classifications."""
        bucket_dist: dict[str, int] = {}
        sender_counts: dict[str, int] = {}

        urgent_count = 0
        action_count = 0
        waiting_count = 0
        fyi_count = 0
        unread_count = 0

        for msg, result in zip(messages, classifications, strict=True):
            # Count by bucket
            bucket_name = result.storage_bucket.display_name
            bucket_dist[bucket_name] = bucket_dist.get(bucket_name, 0) + 1

            # Count by sender
            if msg.from_address:
                sender = msg.from_address.email
                sender_counts[sender] = sender_counts.get(sender, 0) + 1

            # Count action types
            if ActionBucket.URGENT in result.action_buckets:
                urgent_count += 1
            if ActionBucket.ACTION_REQUIRED in result.action_buckets:
                action_count += 1
            if ActionBucket.WAITING_ON in result.action_buckets:
                waiting_count += 1
            if ActionBucket.FYI in result.action_buckets:
                fyi_count += 1

            if not msg.is_read:
                unread_count += 1

        # Top senders
        top_senders = sorted(
            [{"email": k, "count": v} for k, v in sender_counts.items()],
            key=lambda x: x["count"],
            reverse=True,
        )[:10]

        return Summary(
            total_messages=len(messages),
            unread_count=unread_count,
            action_required_count=action_count,
            urgent_count=urgent_count,
            waiting_on_count=waiting_count,
            fyi_count=fyi_count,
            top_senders=top_senders,
            bucket_distribution=bucket_dist,
        )

    def _build_action_queue(
        self,
        messages: list[EmailMessage],
        classifications: list[ClassificationResult],
    ) -> list[ActionItem]:
        """Build prioritized action queue."""
        action_items = []

        for msg, result in zip(messages, classifications, strict=True):
            # Skip if no action needed (check if urgent or action_required in action_buckets)
            has_action = (
                ActionBucket.URGENT in result.action_buckets
                or ActionBucket.ACTION_REQUIRED in result.action_buckets
                or ActionBucket.DELEGATE in result.action_buckets
            )
            if not has_action:
                continue

            # Determine priority
            if ActionBucket.URGENT in result.action_buckets:
                priority = ActionPriority.CRITICAL
            elif ActionBucket.ACTION_REQUIRED in result.action_buckets:
                priority = ActionPriority.HIGH
            elif ActionBucket.DELEGATE in result.action_buckets:
                priority = ActionPriority.MEDIUM
            else:
                priority = ActionPriority.LOW

            # Determine action type
            if ActionBucket.DELEGATE in result.action_buckets:
                action_type = "delegate"
            elif ActionBucket.WAITING_ON in result.action_buckets:
                action_type = "follow_up"
            else:
                action_type = "respond"

            action_items.append(
                ActionItem(
                    message_id=msg.id,
                    priority=priority,
                    title=msg.subject or "(no subject)",
                    description=msg.body_preview[:200] if msg.body_preview else "",
                    sender=msg.from_address.email if msg.from_address else "unknown",
                    sender_name=msg.from_address.name if msg.from_address else None,
                    received_at=msg.received_at,
                    action_type=action_type,
                    bucket=result.storage_bucket.value,
                    tags=[ab.value for ab in result.action_buckets],
                    web_link=msg.web_link,
                )
            )

        # Sort by priority and age
        action_items.sort(
            key=lambda a: (
                list(ActionPriority).index(a.priority),
                -a.age_hours,
            )
        )

        return action_items

    def _build_automation_summary(
        self,
        messages: list[EmailMessage],
        classifications: list[ClassificationResult],
    ) -> AutomationSummary:
        """Build automation summary."""
        automation_senders: dict[str, int] = {}
        low_priority = 0
        needs_review = 0

        for msg, result in zip(messages, classifications, strict=True):
            # Check if classified as automation
            if result.storage_bucket in (
                StorageBucket.AUTOMATIONS_LOW_PRIORITY,
                StorageBucket.AUTOMATIONS_NEEDS_REVIEW,
            ):
                sender = msg.from_address.email if msg.from_address else "unknown"
                automation_senders[sender] = automation_senders.get(sender, 0) + 1

                if result.storage_bucket == StorageBucket.AUTOMATIONS_LOW_PRIORITY:
                    low_priority += 1
                else:
                    needs_review += 1

        return AutomationSummary(
            total_count=sum(automation_senders.values()),
            by_sender=automation_senders,
            low_priority_count=low_priority,
            needs_review_count=needs_review,
        )

    async def format_daily_brief(
        self,
        messages: list[EmailMessage],
        classifications: list[ClassificationResult],
        owed_replies: list[Any] | None = None,
        waiting_on: list[Any] | None = None,
    ) -> MysaMailOutput:
        """Format results specifically for daily brief.
        
        The daily brief focuses on:
        - Top 15 action required items
        - Urgent items (max 10)
        - Waiting on items (max 10)
        - New items by domain bucket
        """
        full_output = await self.format_scan_results(
            messages=messages,
            classifications=classifications,
        )

        # Filter to brief-specific content
        action_queue = [
            a for a in full_output.action_queue
            if a.priority in (ActionPriority.CRITICAL, ActionPriority.HIGH)
        ][:15]

        return MysaMailOutput(
            what_i_found=full_output.what_i_found,
            action_queue=action_queue,
            subscriptions=full_output.subscriptions[:5],  # Just top 5 for brief
            subscription_summary=full_output.subscription_summary,
            automations=full_output.automations,
            proposed_changes=[],  # No changes in brief
            approvals_needed=full_output.approvals_needed,
            operation="brief",
            duration_seconds=self.get_duration(),
            messages_analyzed=len(messages),
        )
