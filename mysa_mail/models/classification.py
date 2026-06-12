"""Classification result models.

This module defines the output models for the email classification system,
including reason codes that explain why a particular classification was made.

Example:
    >>> from mysa_mail.models.classification import ClassificationResult, ReasonCode
    >>> result = ClassificationResult(
    ...     message_id="AAMk...",
    ...     storage_bucket=StorageBucket.WORK_PRIMARY,
    ...     action_buckets=[ActionBucket.ACTION_REQUIRED],
    ...     reason_codes=[ReasonCode.DOMAIN_BUCKET],
    ...     confidence=0.95,
    ... )
"""

from datetime import UTC, datetime
from enum import StrEnum, auto
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from mysa_mail.models.bucket import ActionBucket, StorageBucket


class ReasonCode(StrEnum):
    """Reason codes explaining classification decisions.

    Each classification result includes one or more reason codes that
    explain why a particular bucket or action was assigned. These codes
    provide transparency and auditability for the classification system.

    Attributes:
        DOMAIN_BUCKET: Matched a domain-based routing rule.
        DIRECT_REQUEST: Email contains a direct request or ask.
        APPROVAL_REQUIRED: Classification requires human approval.
        TIME_SENSITIVE: Contains time-sensitive indicators (deadlines, etc.).
        AUTOMATION_SIGNAL: Detected as automated/system-generated email.
        SUBSCRIPTION_SIGNAL: Detected as newsletter/subscription.
        RECEIPT_SIGNAL: Detected as receipt or invoice.
        THREAD_STATE: Classification based on conversation thread state.
        REFERENCE_SIGNAL: Detected as reference/documentation material.
    """

    DOMAIN_BUCKET = auto()
    DIRECT_REQUEST = auto()
    APPROVAL_REQUIRED = auto()
    TIME_SENSITIVE = auto()
    AUTOMATION_SIGNAL = auto()
    SUBSCRIPTION_SIGNAL = auto()
    RECEIPT_SIGNAL = auto()
    THREAD_STATE = auto()
    REFERENCE_SIGNAL = auto()

    @property
    def display_name(self) -> str:
        """Get human-readable display name.

        Returns:
            Formatted display name with proper capitalization.
        """
        return self.name.replace("_", " ").title()

    @property
    def description(self) -> str:
        """Get detailed description of reason code.

        Returns:
            Human-readable explanation of this reason code.
        """
        descriptions: dict[ReasonCode, str] = {
            ReasonCode.DOMAIN_BUCKET: "Matched a domain-based routing rule",
            ReasonCode.DIRECT_REQUEST: "Contains a direct request or question",
            ReasonCode.APPROVAL_REQUIRED: "Requires human review before action",
            ReasonCode.TIME_SENSITIVE: "Contains time-sensitive content or deadlines",
            ReasonCode.AUTOMATION_SIGNAL: "Detected as automated or system-generated",
            ReasonCode.SUBSCRIPTION_SIGNAL: "Detected as newsletter or subscription",
            ReasonCode.RECEIPT_SIGNAL: "Detected as receipt, invoice, or order confirmation",
            ReasonCode.THREAD_STATE: "Based on conversation thread analysis",
            ReasonCode.REFERENCE_SIGNAL: "Detected as reference or documentation",
        }
        return descriptions.get(self, "Unknown reason")


class SignalMatch(BaseModel):
    """Individual signal match from a classifier.

    Represents a single piece of evidence detected by a signal classifier,
    including what was matched and how confident the match is.

    Attributes:
        signal_type: Type of signal detected.
        pattern: The pattern or indicator that matched.
        location: Where in the email the match was found.
        confidence: Confidence score for this match (0.0 to 1.0).
        metadata: Additional signal-specific data.
    """

    model_config = ConfigDict(frozen=True)

    signal_type: str = Field(..., description="Type of signal detected")
    pattern: str = Field(..., description="Pattern that matched")
    location: str = Field(default="unknown", description="Location of match")
    confidence: float = Field(
        default=1.0,
        description="Confidence score",
        ge=0.0,
        le=1.0,
    )
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional data")


class ClassificationResult(BaseModel):
    """Complete classification result for an email.

    This model captures the full classification decision for a single email,
    including storage destination, action tags, reason codes, and confidence.

    Attributes:
        id: Unique identifier for this classification.
        message_id: Microsoft Graph message ID that was classified.
        storage_bucket: Destination storage bucket for the email.
        action_buckets: List of action tags to apply.
        reason_codes: Reason codes explaining the classification.
        confidence: Overall confidence score (0.0 to 1.0).
        signals: Individual signal matches that contributed.
        requires_approval: Whether human approval is needed.
        suggested_actions: List of suggested follow-up actions.
        classified_at: When this classification was made.
        classified_by: Identifier of the classifier version.
    """

    model_config = ConfigDict(frozen=True)

    # Identity
    id: UUID = Field(default_factory=uuid4, description="Classification ID")
    message_id: str = Field(..., description="Email message ID")

    # Classification Results
    storage_bucket: StorageBucket = Field(..., description="Destination bucket")
    action_buckets: list[ActionBucket] = Field(
        default_factory=list,
        description="Action tags to apply",
    )

    # Reasoning
    reason_codes: list[ReasonCode] = Field(
        default_factory=list,
        description="Reasons for classification",
    )
    signals: list[SignalMatch] = Field(
        default_factory=list,
        description="Signal matches found",
    )
    confidence: float = Field(
        default=1.0,
        description="Overall confidence score",
        ge=0.0,
        le=1.0,
    )

    # Workflow
    requires_approval: bool = Field(
        default=False,
        description="Needs human approval",
    )
    suggested_actions: list[str] = Field(
        default_factory=list,
        description="Suggested follow-up actions",
    )

    # Metadata
    classified_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Classification timestamp",
    )
    classified_by: str = Field(
        default="mysa-mail:v0.1.0",
        description="Classifier identifier",
    )

    @property
    def is_high_confidence(self) -> bool:
        """Check if classification has high confidence.

        Returns:
            True if confidence >= 0.8.
        """
        return self.confidence >= 0.8

    @property
    def primary_reason(self) -> ReasonCode | None:
        """Get the primary (first) reason code.

        Returns:
            First reason code or None if empty.
        """
        return self.reason_codes[0] if self.reason_codes else None

    @property
    def needs_action(self) -> bool:
        """Check if email requires user action.

        Returns:
            True if ACTION_REQUIRED or URGENT is in action buckets.
        """
        return any(
            bucket in {ActionBucket.ACTION_REQUIRED, ActionBucket.URGENT}
            for bucket in self.action_buckets
        )


class ClassificationBatch(BaseModel):
    """Batch of classification results.

    Used for processing multiple emails at once and returning
    aggregated results.

    Attributes:
        results: List of individual classification results.
        processed_count: Number of emails processed.
        error_count: Number of emails that failed classification.
        batch_id: Unique identifier for this batch.
        started_at: When batch processing started.
        completed_at: When batch processing completed.
    """

    results: list[ClassificationResult] = Field(
        default_factory=list,
        description="Classification results",
    )
    processed_count: int = Field(default=0, description="Emails processed")
    error_count: int = Field(default=0, description="Emails with errors")
    batch_id: UUID = Field(default_factory=uuid4, description="Batch ID")
    started_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Batch start time",
    )
    completed_at: datetime | None = Field(default=None, description="Batch completion time")

    @property
    def success_rate(self) -> float:
        """Calculate batch success rate.

        Returns:
            Percentage of successfully processed emails.
        """
        total = self.processed_count + self.error_count
        if total == 0:
            return 1.0
        return self.processed_count / total

    @property
    def needs_approval_count(self) -> int:
        """Count results requiring approval.

        Returns:
            Number of results needing human approval.
        """
        return sum(1 for r in self.results if r.requires_approval)
