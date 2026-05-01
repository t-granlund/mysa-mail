"""Actionability signal detector.

This module detects signals indicating that an email requires action,
has time-sensitive content, or contains direct requests.

Example:
    >>> signal = ActionabilitySignal()
    >>> matches = await signal.detect(message)
    >>> if matches:
    ...     print("Action required detected")
"""

import re
from dataclasses import dataclass
from enum import StrEnum, auto

from dbos import DBOS

from mysa_mail.models.classification import SignalMatch
from mysa_mail.models.email import EmailMessage
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class ActionType(StrEnum):
    """Types of actions detected in emails."""

    DIRECT_REQUEST = auto()
    TIME_SENSITIVE = auto()
    APPROVAL_NEEDED = auto()
    RESPONSE_REQUIRED = auto()
    MEETING_REQUEST = auto()
    REVIEW_REQUIRED = auto()
    DEADLINE = auto()
    QUESTION = auto()


@dataclass(frozen=True)
class ActionIndicator:
    """Indicator pattern for action detection.

    Attributes:
        pattern: Regex pattern to match.
        location: Where to look (subject, body_preview).
        confidence: Base confidence for this indicator.
        action_type: Type of action indicated.
    """

    pattern: str
    location: str
    confidence: float
    action_type: ActionType


# Action indicators with patterns
ACTION_INDICATORS: list[ActionIndicator] = [
    # Direct requests
    ActionIndicator(
        r"please\s+(review|approve|sign|confirm|respond|reply)",
        "body_preview",
        0.85,
        ActionType.DIRECT_REQUEST,
    ),
    ActionIndicator(
        r"can\s+you\s+(please\s+)?(review|check|look|help|send|provide)",
        "body_preview",
        0.8,
        ActionType.DIRECT_REQUEST,
    ),
    ActionIndicator(
        r"would\s+you\s+(please\s+)?(mind|be\s+able)",
        "body_preview",
        0.75,
        ActionType.DIRECT_REQUEST,
    ),
    ActionIndicator(
        r"need\s+(you|your)\s+(to|input|feedback|approval)",
        "body_preview",
        0.85,
        ActionType.DIRECT_REQUEST,
    ),
    ActionIndicator(
        r"action\s+required",
        "subject",
        0.95,
        ActionType.DIRECT_REQUEST,
    ),
    ActionIndicator(
        r"action\s+needed",
        "subject",
        0.9,
        ActionType.DIRECT_REQUEST,
    ),
    # Time sensitive
    ActionIndicator(
        r"urgent",
        "subject",
        0.9,
        ActionType.TIME_SENSITIVE,
    ),
    ActionIndicator(
        r"asap",
        "body_preview",
        0.85,
        ActionType.TIME_SENSITIVE,
    ),
    ActionIndicator(
        r"time[- ]sensitive",
        "subject",
        0.9,
        ActionType.TIME_SENSITIVE,
    ),
    ActionIndicator(
        r"immediate\s+(attention|action|response)",
        "body_preview",
        0.9,
        ActionType.TIME_SENSITIVE,
    ),
    ActionIndicator(
        r"as\s+soon\s+as\s+possible",
        "body_preview",
        0.85,
        ActionType.TIME_SENSITIVE,
    ),
    # Deadlines
    ActionIndicator(
        r"(deadline|due)\s*[:=]?\s*(today|tomorrow|monday|tuesday|wednesday|thursday|friday)",
        "body_preview",
        0.9,
        ActionType.DEADLINE,
    ),
    ActionIndicator(
        r"(by|before)\s+(end\s+of\s+day|eod|cob)",
        "body_preview",
        0.9,
        ActionType.DEADLINE,
    ),
    ActionIndicator(
        r"due\s+(by|on|before)\s+\d{1,2}[/-]\d{1,2}",
        "body_preview",
        0.85,
        ActionType.DEADLINE,
    ),
    ActionIndicator(
        r"deadline\s+is",
        "body_preview",
        0.85,
        ActionType.DEADLINE,
    ),
    # Approval needed
    ActionIndicator(
        r"(needs?|requires?)\s+(your\s+)?approval",
        "body_preview",
        0.9,
        ActionType.APPROVAL_NEEDED,
    ),
    ActionIndicator(
        r"awaiting\s+(your\s+)?approval",
        "body_preview",
        0.9,
        ActionType.APPROVAL_NEEDED,
    ),
    ActionIndicator(
        r"please\s+approve",
        "body_preview",
        0.9,
        ActionType.APPROVAL_NEEDED,
    ),
    ActionIndicator(
        r"approval\s+(required|needed|requested)",
        "subject",
        0.9,
        ActionType.APPROVAL_NEEDED,
    ),
    ActionIndicator(
        r"for\s+(your\s+)?approval",
        "subject",
        0.85,
        ActionType.APPROVAL_NEEDED,
    ),
    # Response required
    ActionIndicator(
        r"(response|reply)\s+(required|needed|requested)",
        "subject",
        0.9,
        ActionType.RESPONSE_REQUIRED,
    ),
    ActionIndicator(
        r"please\s+(respond|reply)",
        "body_preview",
        0.8,
        ActionType.RESPONSE_REQUIRED,
    ),
    ActionIndicator(
        r"waiting\s+(for|on)\s+(your\s+)?(response|reply|feedback)",
        "body_preview",
        0.8,
        ActionType.RESPONSE_REQUIRED,
    ),
    # Meeting requests
    ActionIndicator(
        r"meeting\s+(request|invitation)",
        "subject",
        0.85,
        ActionType.MEETING_REQUEST,
    ),
    ActionIndicator(
        r"calendar\s+invite",
        "subject",
        0.85,
        ActionType.MEETING_REQUEST,
    ),
    ActionIndicator(
        r"schedule\s+a\s+(call|meeting)",
        "body_preview",
        0.8,
        ActionType.MEETING_REQUEST,
    ),
    # Review required
    ActionIndicator(
        r"(review|feedback)\s+(required|needed|requested)",
        "subject",
        0.85,
        ActionType.REVIEW_REQUIRED,
    ),
    ActionIndicator(
        r"please\s+(review|provide\s+feedback)",
        "body_preview",
        0.8,
        ActionType.REVIEW_REQUIRED,
    ),
    ActionIndicator(
        r"for\s+(your\s+)?review",
        "subject",
        0.8,
        ActionType.REVIEW_REQUIRED,
    ),
    # Questions
    ActionIndicator(
        r"\?",
        "subject",
        0.6,
        ActionType.QUESTION,
    ),
    ActionIndicator(
        r"question\s+(about|regarding|for)",
        "subject",
        0.75,
        ActionType.QUESTION,
    ),
]


class ActionabilitySignal:
    """Actionability signal detector.

    Detects emails requiring action based on content patterns,
    urgency indicators, and deadline detection.

    Attributes:
        indicators: List of action indicators to check.
        _compiled_patterns: Cached compiled regex patterns.
    """

    def __init__(
        self,
        indicators: list[ActionIndicator] | None = None,
    ) -> None:
        """Initialize actionability signal detector.

        Args:
            indicators: Custom indicators. Uses defaults if not provided.
        """
        self.indicators = indicators or ACTION_INDICATORS
        self._compiled_patterns: dict[str, re.Pattern[str]] = {}
        self._compile_patterns()

    @property
    def name(self) -> str:
        """Get signal name."""
        return "actionability"

    def _compile_patterns(self) -> None:
        """Pre-compile regex patterns for efficiency."""
        for indicator in self.indicators:
            if indicator.pattern not in self._compiled_patterns:
                try:
                    self._compiled_patterns[indicator.pattern] = re.compile(
                        indicator.pattern,
                        re.IGNORECASE,
                    )
                except re.error as e:
                    logger.warning(
                        "Invalid action pattern",
                        pattern=indicator.pattern,
                        error=str(e),
                    )

    def _get_field_value(self, message: EmailMessage, location: str) -> str:
        """Get the field value to check for a given location."""
        if location == "subject":
            return message.subject
        if location == "body_preview":
            return message.body_preview
        return ""

    @DBOS.step()
    async def detect(self, message: EmailMessage) -> list[SignalMatch]:
        """Detect actionability signals in an email.

        Args:
            message: Email message to analyze.

        Returns:
            List of action signal matches.
        """
        matches: list[SignalMatch] = []
        action_types_found: set[ActionType] = set()

        # Check email importance flag
        if message.is_urgent:
            matches.append(
                SignalMatch(
                    signal_type="actionability",
                    pattern="importance:high",
                    location="metadata",
                    confidence=0.85,
                    metadata={
                        "action_type": ActionType.TIME_SENSITIVE.value,
                        "source": "importance_flag",
                    },
                )
            )
            action_types_found.add(ActionType.TIME_SENSITIVE)

        # Check pattern indicators
        for indicator in self.indicators:
            compiled = self._compiled_patterns.get(indicator.pattern)
            if not compiled:
                continue

            field_value = self._get_field_value(message, indicator.location)
            if not field_value:
                continue

            match_result = compiled.search(field_value)
            if match_result:
                # Limit to one match per action type
                if indicator.action_type in action_types_found:
                    continue
                action_types_found.add(indicator.action_type)

                match = SignalMatch(
                    signal_type="actionability",
                    pattern=indicator.pattern,
                    location=indicator.location,
                    confidence=indicator.confidence,
                    metadata={
                        "action_type": indicator.action_type.value,
                        "matched_text": match_result.group(0),
                    },
                )
                matches.append(match)

        if matches:
            logger.debug(
                "Action signals detected",
                count=len(matches),
                action_types=[at.value for at in action_types_found],
            )

        return matches

    def get_priority_score(self, matches: list[SignalMatch]) -> int:
        """Calculate priority score based on action types detected.

        Args:
            matches: List of signal matches.

        Returns:
            Priority score (lower = higher priority).
        """
        if not matches:
            return 100

        # Priority mapping (lower = more urgent)
        priority_map = {
            ActionType.TIME_SENSITIVE: 1,
            ActionType.DEADLINE: 2,
            ActionType.APPROVAL_NEEDED: 3,
            ActionType.DIRECT_REQUEST: 4,
            ActionType.RESPONSE_REQUIRED: 5,
            ActionType.REVIEW_REQUIRED: 6,
            ActionType.MEETING_REQUEST: 7,
            ActionType.QUESTION: 8,
        }

        min_priority = 100
        for match in matches:
            action_type_str = match.metadata.get("action_type", "")
            try:
                action_type = ActionType(action_type_str)
                priority = priority_map.get(action_type, 50)
                min_priority = min(min_priority, priority)
            except ValueError:
                continue

        return min_priority
