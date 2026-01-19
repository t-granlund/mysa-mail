"""Automation handling workflow.

This module provides workflows for handling automated/system-generated
emails including categorization and archival.

Example:
    >>> handler = AutomationHandler()
    >>> action = await handler.determine_action(message, signals)
    >>> print(f"Action: {action.action_type}")
"""

from dataclasses import dataclass
from enum import StrEnum, auto

from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.classification import SignalMatch
from mysa_mail.models.email import EmailMessage
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class AutomationAction(StrEnum):
    """Actions for automated emails."""

    ARCHIVE_LOW_PRIORITY = auto()
    KEEP_FOR_REVIEW = auto()
    FORWARD_TO_TEAM = auto()
    CREATE_TASK = auto()


@dataclass
class AutomationDecision:
    """Decision for handling an automated email.

    Attributes:
        action_type: Recommended action.
        storage_bucket: Where to file the email.
        action_buckets: Action tags to apply.
        reason: Explanation for the decision.
        confidence: Confidence in the decision.
    """

    action_type: AutomationAction
    storage_bucket: StorageBucket
    action_buckets: list[ActionBucket]
    reason: str
    confidence: float


class AutomationHandler:
    """Handler for automated email processing.

    Determines appropriate actions for automated/system-generated
    emails based on content analysis and sender patterns.
    """

    # Categories of automated emails that need attention
    IMPORTANT_CATEGORIES: set[str] = {
        "alert",
        "security",
        "error",
        "failure",
        "critical",
    }

    # Categories that are typically low priority
    LOW_PRIORITY_CATEGORIES: set[str] = {
        "notification",
        "update",
        "report",
        "digest",
        "summary",
    }

    def __init__(self) -> None:
        """Initialize automation handler."""
        pass

    def _extract_category(self, signals: list[SignalMatch]) -> str | None:
        """Extract automation category from signals.

        Args:
            signals: Automation signals detected.

        Returns:
            Category string or None.
        """
        for signal in signals:
            if signal.signal_type == "automation":
                category = signal.metadata.get("category")
                if category:
                    return str(category).lower()
        return None

    def _is_important_automation(self, message: EmailMessage, category: str | None) -> bool:
        """Check if automation email is important.

        Args:
            message: Email message.
            category: Detected category.

        Returns:
            True if automation is important.
        """
        # Check category
        if category and category in self.IMPORTANT_CATEGORIES:
            return True

        # Check subject for important keywords
        subject_lower = message.subject.lower()
        important_keywords = ["alert", "error", "fail", "critical", "urgent", "security"]
        if any(kw in subject_lower for kw in important_keywords):
            return True

        # Check importance flag
        if message.is_urgent:
            return True

        return False

    async def determine_action(
        self,
        message: EmailMessage,
        signals: list[SignalMatch],
    ) -> AutomationDecision:
        """Determine appropriate action for an automated email.

        Args:
            message: Automated email message.
            signals: Automation signals detected.

        Returns:
            AutomationDecision with recommended handling.
        """
        category = self._extract_category(signals)
        is_important = self._is_important_automation(message, category)

        if is_important:
            return AutomationDecision(
                action_type=AutomationAction.KEEP_FOR_REVIEW,
                storage_bucket=StorageBucket.AUTOMATIONS_NEEDS_REVIEW,
                action_buckets=[ActionBucket.ACTION_REQUIRED],
                reason=f"Important automation: {category or 'urgency detected'}",
                confidence=0.85,
            )

        # Check for low priority indicators
        if category and category in self.LOW_PRIORITY_CATEGORIES:
            return AutomationDecision(
                action_type=AutomationAction.ARCHIVE_LOW_PRIORITY,
                storage_bucket=StorageBucket.AUTOMATIONS_LOW_PRIORITY,
                action_buckets=[ActionBucket.FYI],
                reason=f"Low priority automation: {category}",
                confidence=0.9,
            )

        # Default: needs review
        return AutomationDecision(
            action_type=AutomationAction.KEEP_FOR_REVIEW,
            storage_bucket=StorageBucket.AUTOMATIONS_NEEDS_REVIEW,
            action_buckets=[ActionBucket.READ_LATER],
            reason="Unknown automation type - needs review",
            confidence=0.7,
        )

    async def process_batch(
        self,
        messages: list[tuple[EmailMessage, list[SignalMatch]]],
    ) -> list[AutomationDecision]:
        """Process a batch of automated emails.

        Args:
            messages: List of (message, signals) tuples.

        Returns:
            List of AutomationDecision for each message.
        """
        decisions: list[AutomationDecision] = []
        for message, signals in messages:
            decision = await self.determine_action(message, signals)
            decisions.append(decision)
            logger.debug(
                "Automation decision",
                message_id=message.id,
                action=decision.action_type.value,
                bucket=decision.storage_bucket.value,
            )
        return decisions
