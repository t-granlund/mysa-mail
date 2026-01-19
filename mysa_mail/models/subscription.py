"""Subscription card models.

This module defines models for tracking email subscriptions (newsletters,
marketing emails, automated notifications). The subscription system helps
manage recurring emails with approval workflows.

Example:
    >>> from mysa_mail.models.subscription import SubscriptionCard
    >>> card = SubscriptionCard(
    ...     sender_domain="newsletter.example.com",
    ...     sender_email="updates@newsletter.example.com",
    ...     display_name="Example Newsletter",
    ...     frequency=SubscriptionFrequency.WEEKLY,
    ... )
"""

from datetime import UTC, datetime
from enum import StrEnum, auto
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class SubscriptionFrequency(StrEnum):
    """Frequency classification for subscriptions.

    Attributes:
        DAILY: Sent every day or multiple times per day.
        WEEKLY: Sent about once per week.
        MONTHLY: Sent about once per month.
        QUARTERLY: Sent about once per quarter.
        IRREGULAR: No consistent schedule.
        UNKNOWN: Frequency not yet determined.
    """

    DAILY = auto()
    WEEKLY = auto()
    MONTHLY = auto()
    QUARTERLY = auto()
    IRREGULAR = auto()
    UNKNOWN = auto()

    @property
    def display_name(self) -> str:
        """Get human-readable display name.

        Returns:
            Capitalized frequency name.
        """
        return self.name.title()

    @property
    def expected_days_between(self) -> int | None:
        """Get expected days between emails.

        Returns:
            Approximate days between sends, or None if unknown.
        """
        frequency_days: dict[SubscriptionFrequency, int | None] = {
            SubscriptionFrequency.DAILY: 1,
            SubscriptionFrequency.WEEKLY: 7,
            SubscriptionFrequency.MONTHLY: 30,
            SubscriptionFrequency.QUARTERLY: 90,
            SubscriptionFrequency.IRREGULAR: None,
            SubscriptionFrequency.UNKNOWN: None,
        }
        return frequency_days.get(self)


class SuggestedAction(StrEnum):
    """Suggested action for a subscription.
    
    Attributes:
        KEEP: Keep receiving, valuable subscription.
        UNSUBSCRIBE: Low engagement, recommend unsubscribe.
        DIGEST: High volume, consider digest mode.
        ROUTE: Route to specific folder.
        REVIEW: Needs manual review.
    """
    
    KEEP = auto()
    UNSUBSCRIBE = auto()
    DIGEST = auto()
    ROUTE = auto()
    REVIEW = auto()
    
    @property
    def display_name(self) -> str:
        """Get human-readable display name."""
        names: dict[SuggestedAction, str] = {
            SuggestedAction.KEEP: "Keep",
            SuggestedAction.UNSUBSCRIBE: "Unsubscribe",
            SuggestedAction.DIGEST: "Switch to Digest",
            SuggestedAction.ROUTE: "Route to Folder",
            SuggestedAction.REVIEW: "Needs Review",
        }
        return names.get(self, self.name.title())
    
    @property
    def emoji(self) -> str:
        """Get emoji representation."""
        emojis: dict[SuggestedAction, str] = {
            SuggestedAction.KEEP: "✅",
            SuggestedAction.UNSUBSCRIBE: "🚫",
            SuggestedAction.DIGEST: "📰",
            SuggestedAction.ROUTE: "📁",
            SuggestedAction.REVIEW: "👀",
        }
        return emojis.get(self, "❓")


class SubscriptionStatus(StrEnum):
    """Status of a subscription.

    Attributes:
        PENDING_REVIEW: Awaiting user decision.
        KEPT: User wants to continue receiving.
        UNSUBSCRIBED: User has unsubscribed.
        BLOCKED: Sender is blocked.
        AUTO_ARCHIVED: Automatically archived (low engagement).
    """

    PENDING_REVIEW = auto()
    KEPT = auto()
    UNSUBSCRIBED = auto()
    BLOCKED = auto()
    AUTO_ARCHIVED = auto()

    @property
    def display_name(self) -> str:
        """Get human-readable display name.

        Returns:
            Formatted status name.
        """
        return self.name.replace("_", " ").title()

    @property
    def emoji(self) -> str:
        """Get emoji representation.

        Returns:
            Emoji for this status.
        """
        emojis: dict[SubscriptionStatus, str] = {
            SubscriptionStatus.PENDING_REVIEW: "🔍",
            SubscriptionStatus.KEPT: "✅",
            SubscriptionStatus.UNSUBSCRIBED: "🚫",
            SubscriptionStatus.BLOCKED: "⛔",
            SubscriptionStatus.AUTO_ARCHIVED: "📦",
        }
        return emojis.get(self, "❓")

    @property
    def is_active(self) -> bool:
        """Check if subscription is actively receiving.

        Returns:
            True if still receiving emails.
        """
        return self in {SubscriptionStatus.PENDING_REVIEW, SubscriptionStatus.KEPT}


class SubscriptionCard(BaseModel):
    """Subscription tracking card.

    Tracks a single email subscription with metadata, engagement stats,
    and status. Cards are created when subscription signals are detected.

    Attributes:
        id: Unique card identifier.
        sender_domain: Domain of the subscription sender.
        sender_email: Full email address of sender.
        display_name: Human-readable name for the subscription.
        description: Auto-generated or user description.
        status: Current subscription status.
        frequency: Email frequency classification.
        message_count: Total messages received.
        unread_count: Messages not yet read.
        first_seen_at: When first email was detected.
        last_seen_at: When most recent email was received.
        last_opened_at: When user last opened an email.
        engagement_score: Calculated engagement metric (0-100).
        unsubscribe_link: Detected unsubscribe URL.
        sample_subjects: Sample subject lines for reference.
        tags: User-defined tags.
        suggested_action: AI-suggested action for this subscription.
        risk_notes: Notes about potential risks of unsubscribing.
    """

    model_config = ConfigDict(frozen=True)

    # Identity
    id: UUID = Field(default_factory=uuid4, description="Card ID")
    sender_domain: str = Field(..., description="Sender domain")
    sender_email: str = Field(..., description="Sender email address")
    display_name: str = Field(default="", description="Display name")
    description: str = Field(default="", description="Description")

    # Status
    status: SubscriptionStatus = Field(
        default=SubscriptionStatus.PENDING_REVIEW,
        description="Current status",
    )
    frequency: SubscriptionFrequency = Field(
        default=SubscriptionFrequency.UNKNOWN,
        description="Email frequency",
    )
    
    # Suggested Action
    suggested_action: SuggestedAction = Field(
        default=SuggestedAction.REVIEW,
        description="AI-suggested action",
    )
    action_reason: str = Field(
        default="",
        description="Reason for suggested action",
    )

    # Engagement Metrics
    message_count: int = Field(default=0, description="Total messages", ge=0)
    unread_count: int = Field(default=0, description="Unread messages", ge=0)
    opened_count: int = Field(default=0, description="Messages opened", ge=0)
    clicked_count: int = Field(default=0, description="Messages with link clicks", ge=0)
    engagement_score: float = Field(
        default=0.0,
        description="Engagement score (0-100)",
        ge=0.0,
        le=100.0,
    )
    
    # Volume Metrics (for frequency analysis)
    messages_30d: int = Field(default=0, description="Messages in last 30 days", ge=0)
    messages_90d: int = Field(default=0, description="Messages in last 90 days", ge=0)
    avg_days_between: float | None = Field(
        default=None,
        description="Average days between messages",
    )

    # Timestamps
    first_seen_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="First email timestamp",
    )
    last_seen_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Last email timestamp",
    )
    last_opened_at: datetime | None = Field(
        default=None,
        description="Last opened timestamp",
    )
    status_changed_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Status change timestamp",
    )

    # Mailing List Headers
    list_id: str | None = Field(
        default=None,
        description="List-ID header value",
    )
    unsubscribe_url: str | None = Field(
        default=None,
        description="HTTP unsubscribe URL",
    )
    unsubscribe_mailto: str | None = Field(
        default=None,
        description="Mailto unsubscribe address",
    )
    list_unsubscribe_header: str | None = Field(
        default=None,
        description="Raw List-Unsubscribe header value",
    )
    
    # Legacy field for backwards compatibility
    unsubscribe_link: str | None = Field(
        default=None,
        description="Detected unsubscribe URL (deprecated, use unsubscribe_url)",
    )
    
    # Risk Assessment
    is_business_critical: bool = Field(
        default=False,
        description="From a business-critical sender",
    )
    risk_notes: str = Field(
        default="",
        description="Notes about unsubscribe risks",
    )
    risk_level: str = Field(
        default="low",
        description="Risk level: low, medium, high",
    )

    # Reference Data
    sample_subjects: list[str] = Field(
        default_factory=list,
        description="Sample subject lines (5-10)",
    )
    sample_message_ids: list[str] = Field(
        default_factory=list,
        description="Sample message IDs for reference",
    )
    tags: list[str] = Field(default_factory=list, description="User tags")
    notes: str = Field(default="", description="User notes")

    @property
    def read_rate(self) -> float:
        """Calculate read rate percentage.

        Returns:
            Percentage of messages read (0-100).
        """
        if self.message_count == 0:
            return 0.0
        read_count = self.message_count - self.unread_count
        return (read_count / self.message_count) * 100

    @property
    def days_since_last_email(self) -> float:
        """Days since last email received.

        Returns:
            Number of days since last_seen_at.
        """
        delta = datetime.now(UTC) - self.last_seen_at.replace(tzinfo=UTC)
        return delta.total_seconds() / (24 * 3600)

    @property
    def is_stale(self) -> bool:
        """Check if subscription appears inactive.

        Returns:
            True if no email received in expected timeframe.
        """
        expected_days = self.frequency.expected_days_between
        if expected_days is None:
            return self.days_since_last_email > 90
        return self.days_since_last_email > (expected_days * 3)

    @property
    def needs_attention(self) -> bool:
        """Check if card needs user attention.

        Returns:
            True if pending review or has high unread count.
        """
        return (
            self.status == SubscriptionStatus.PENDING_REVIEW
            or self.unread_count >= 10
        )

    @property
    def effective_display_name(self) -> str:
        """Get display name with fallback to domain.

        Returns:
            Display name or sender domain.
        """
        return self.display_name or self.sender_domain

    def with_updated_status(self, new_status: SubscriptionStatus) -> "SubscriptionCard":
        """Create copy with updated status.

        Args:
            new_status: New status to set.

        Returns:
            New SubscriptionCard with updated status and timestamp.
        """
        return self.model_copy(
            update={
                "status": new_status,
                "status_changed_at": datetime.now(UTC),
            }
        )

    def with_new_message(self, subject: str | None = None) -> "SubscriptionCard":
        """Create copy with incremented message count.

        Args:
            subject: Optional subject to add to samples.

        Returns:
            New SubscriptionCard with updated counts.
        """
        updates: dict[str, object] = {
            "message_count": self.message_count + 1,
            "unread_count": self.unread_count + 1,
            "last_seen_at": datetime.now(UTC),
        }
        if subject and subject not in self.sample_subjects:
            samples = list(self.sample_subjects)[:4]  # Keep max 5
            samples.append(subject)
            updates["sample_subjects"] = samples
        return self.model_copy(update=updates)


class SubscriptionSummary(BaseModel):
    """Summary statistics for subscription management.

    Aggregates subscription data for dashboard display.

    Attributes:
        total_subscriptions: Total tracked subscriptions.
        pending_review: Subscriptions awaiting decision.
        kept: Active kept subscriptions.
        unsubscribed: Unsubscribed count.
        total_messages: Total messages across all subscriptions.
        total_unread: Total unread messages.
        low_engagement: Subscriptions with low engagement.
    """

    total_subscriptions: int = Field(default=0, description="Total count")
    pending_review: int = Field(default=0, description="Pending review")
    kept: int = Field(default=0, description="Kept subscriptions")
    unsubscribed: int = Field(default=0, description="Unsubscribed")
    total_messages: int = Field(default=0, description="Total messages")
    total_unread: int = Field(default=0, description="Total unread")
    low_engagement: int = Field(default=0, description="Low engagement count")
    average_engagement: float = Field(default=0.0, description="Avg engagement")

    @classmethod
    def from_cards(cls, cards: list[SubscriptionCard]) -> "SubscriptionSummary":
        """Generate summary from list of subscription cards.

        Args:
            cards: List of subscription cards to summarize.

        Returns:
            SubscriptionSummary with calculated metrics.
        """
        if not cards:
            return cls()

        return cls(
            total_subscriptions=len(cards),
            pending_review=sum(
                1 for c in cards if c.status == SubscriptionStatus.PENDING_REVIEW
            ),
            kept=sum(1 for c in cards if c.status == SubscriptionStatus.KEPT),
            unsubscribed=sum(
                1 for c in cards if c.status == SubscriptionStatus.UNSUBSCRIBED
            ),
            total_messages=sum(c.message_count for c in cards),
            total_unread=sum(c.unread_count for c in cards),
            low_engagement=sum(1 for c in cards if c.engagement_score < 20),
            average_engagement=sum(c.engagement_score for c in cards) / len(cards),
        )
