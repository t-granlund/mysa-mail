"""Bucket enumerations for email classification.

This module defines the canonical bucket system used to categorize and
route emails. The system uses two types of buckets:

1. **Action Buckets** (overlay tags): Indicate what action is needed
2. **Storage Buckets**: Determine where emails are filed

Example:
    >>> from mysa_mail.models.bucket import ActionBucket, StorageBucket
    >>> classification = ClassificationResult(
    ...     action_bucket=ActionBucket.ACTION_REQUIRED,
    ...     storage_bucket=StorageBucket.WORK_PRIMARY,
    ... )
"""

from enum import StrEnum, auto


class ActionBucket(StrEnum):
    """Action bucket overlay tags indicating required actions.

    These buckets are applied as tags/labels to indicate what action
    is needed for an email. Multiple action buckets can be applied
    to a single email.

    Attributes:
        ACTION_REQUIRED: Needs explicit response or action from the user.
        URGENT: Time-sensitive, needs immediate attention.
        WAITING_ON: Waiting for external response (e.g., sent email awaiting reply).
        DELEGATE: Should be delegated or forwarded to someone else.
        READ_LATER: Not urgent, can be read when time permits.
        FYI: Informational only, no action needed.
    """

    ACTION_REQUIRED = auto()
    URGENT = auto()
    WAITING_ON = auto()
    DELEGATE = auto()
    READ_LATER = auto()
    FYI = auto()

    @property
    def display_name(self) -> str:
        """Get human-readable display name.

        Returns:
            Formatted display name with proper capitalization.
        """
        return self.name.replace("_", " ").title()

    @property
    def emoji(self) -> str:
        """Get emoji representation for UI display.

        Returns:
            Emoji character representing this bucket.
        """
        emoji_map: dict[ActionBucket, str] = {
            ActionBucket.ACTION_REQUIRED: "🎯",
            ActionBucket.URGENT: "🔥",
            ActionBucket.WAITING_ON: "⏳",
            ActionBucket.DELEGATE: "👋",
            ActionBucket.READ_LATER: "📚",
            ActionBucket.FYI: "ℹ️",
        }
        return emoji_map.get(self, "📧")

    @property
    def priority(self) -> int:
        """Get priority level for sorting (lower = higher priority).

        Returns:
            Integer priority level from 1 (highest) to 6 (lowest).
        """
        priority_map: dict[ActionBucket, int] = {
            ActionBucket.URGENT: 1,
            ActionBucket.ACTION_REQUIRED: 2,
            ActionBucket.DELEGATE: 3,
            ActionBucket.WAITING_ON: 4,
            ActionBucket.READ_LATER: 5,
            ActionBucket.FYI: 6,
        }
        return priority_map.get(self, 99)


class StorageBucket(StrEnum):
    """Storage bucket categories determining where emails are filed.

    These buckets represent folder/label destinations for email organization.
    Each email should be routed to exactly one storage bucket.

    Business Categories:
        WORK_PRIMARY: Work Primary related business emails.
        WORK_BRAND_A: Work Brand A franchise business emails.
        WORK_BRAND_B: Work Brand B franchise business emails.
        WORK_BRAND_C: Work Brand C business emails.

    Subscription Management:
        SUBSCRIPTIONS_REVIEW: Subscriptions pending user review.
        SUBSCRIPTIONS_KEPT: Approved subscriptions to continue receiving.

    Automation Handling:
        AUTOMATIONS_LOW_PRIORITY: Low-priority automated emails.
        AUTOMATIONS_NEEDS_REVIEW: Automated emails requiring review.

    Document Types:
        RECEIPTS_INVOICES: Receipts, invoices, and financial documents.
        REFERENCE: Reference materials for future lookup.

    General:
        ARCHIVE: General archive for processed emails.
    """

    # Business/Brand Categories
    WORK_PRIMARY = auto()
    WORK_BRAND_A = auto()
    WORK_BRAND_B = auto()
    WORK_BRAND_C = auto()

    # Subscription Management
    SUBSCRIPTIONS_REVIEW = auto()
    SUBSCRIPTIONS_KEPT = auto()

    # Automation Handling
    AUTOMATIONS_LOW_PRIORITY = auto()
    AUTOMATIONS_NEEDS_REVIEW = auto()

    # Document Types
    RECEIPTS_INVOICES = auto()
    REFERENCE = auto()

    # General
    ARCHIVE = auto()

    @property
    def display_name(self) -> str:
        """Get human-readable display name.

        Returns:
            Formatted display name with proper capitalization.
        """
        name_overrides: dict[StorageBucket, str] = {
            StorageBucket.WORK_PRIMARY: "Work Primary",
            StorageBucket.WORK_BRAND_B: "Work Brand B",
            StorageBucket.RECEIPTS_INVOICES: "Receipts & Invoices",
        }
        if self in name_overrides:
            return name_overrides[self]
        return self.name.replace("_", " ").title()

    @property
    def emoji(self) -> str:
        """Get emoji representation for UI display.

        Returns:
            Emoji character representing this bucket.
        """
        emoji_map: dict[StorageBucket, str] = {
            StorageBucket.WORK_PRIMARY: "🏢",
            StorageBucket.WORK_BRAND_A: "🇫🇷",
            StorageBucket.WORK_BRAND_B: "💅",
            StorageBucket.WORK_BRAND_C: "✂️",
            StorageBucket.SUBSCRIPTIONS_REVIEW: "📬",
            StorageBucket.SUBSCRIPTIONS_KEPT: "📨",
            StorageBucket.AUTOMATIONS_LOW_PRIORITY: "🤖",
            StorageBucket.AUTOMATIONS_NEEDS_REVIEW: "🔍",
            StorageBucket.RECEIPTS_INVOICES: "🧾",
            StorageBucket.REFERENCE: "📁",
            StorageBucket.ARCHIVE: "🗄️",
        }
        return emoji_map.get(self, "📂")

    @property
    def is_business_bucket(self) -> bool:
        """Check if this is a business/brand bucket.

        Returns:
            True if this bucket represents a business category.
        """
        return self in {
            StorageBucket.WORK_PRIMARY,
            StorageBucket.WORK_BRAND_A,
            StorageBucket.WORK_BRAND_B,
            StorageBucket.WORK_BRAND_C,
        }

    @property
    def is_subscription_bucket(self) -> bool:
        """Check if this is a subscription-related bucket.

        Returns:
            True if this bucket is for subscription management.
        """
        return self in {
            StorageBucket.SUBSCRIPTIONS_REVIEW,
            StorageBucket.SUBSCRIPTIONS_KEPT,
        }

    @property
    def is_automation_bucket(self) -> bool:
        """Check if this is an automation-related bucket.

        Returns:
            True if this bucket is for automated emails.
        """
        return self in {
            StorageBucket.AUTOMATIONS_LOW_PRIORITY,
            StorageBucket.AUTOMATIONS_NEEDS_REVIEW,
        }

    @classmethod
    def get_business_buckets(cls) -> list["StorageBucket"]:
        """Get all business/brand buckets.

        Returns:
            List of business-related storage buckets.
        """
        return [bucket for bucket in cls if bucket.is_business_bucket]
