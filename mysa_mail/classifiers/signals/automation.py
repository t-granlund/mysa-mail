"""Automation signal detector.

This module detects signals indicating automated/system-generated emails
such as notifications, alerts, and automated reports.

Example:
    >>> signal = AutomationSignal()
    >>> matches = await signal.detect(message)
    >>> if matches:
    ...     print("Automated email detected")
"""

import re
from dataclasses import dataclass

from dbos import DBOS

from mysa_mail.models.classification import SignalMatch
from mysa_mail.models.email import EmailMessage
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class AutomationIndicator:
    """Indicator pattern for automation detection.

    Attributes:
        pattern: Regex pattern to match.
        location: Where to look (subject, from, body_preview).
        confidence: Base confidence for this indicator.
        category: Type of automation (notification, alert, report, etc.).
    """

    pattern: str
    location: str
    confidence: float
    category: str


# Common automation indicators
AUTOMATION_INDICATORS: list[AutomationIndicator] = [
    # No-reply addresses
    AutomationIndicator(
        r"no[-_]?reply@",
        "from",
        0.9,
        "no-reply",
    ),
    # Support ticketing systems (automated)
    AutomationIndicator(
        r"@freshdesk\.com$",
        "from",
        0.9,
        "support-ticket",
    ),
    # Microsoft system notifications
    AutomationIndicator(
        r"@messaging\.microsoft\.com$",
        "from",
        0.9,
        "system",
    ),
    AutomationIndicator(
        r"quarantine@",
        "from",
        0.9,
        "system",
    ),
    AutomationIndicator(
        r"@zendesk\.com$",
        "from",
        0.9,
        "support-ticket",
    ),
    AutomationIndicator(
        r"@helpscout\.net$",
        "from",
        0.9,
        "support-ticket",
    ),
    AutomationIndicator(
        r"@intercom\.io$",
        "from",
        0.9,
        "support-ticket",
    ),
    AutomationIndicator(
        r"support@",
        "from",
        0.7,
        "support",
    ),
    AutomationIndicator(
        r"donotreply@",
        "from",
        0.9,
        "no-reply",
    ),
    AutomationIndicator(
        r"noreply@",
        "from",
        0.9,
        "no-reply",
    ),
    # Notification addresses
    AutomationIndicator(
        r"notifications?@",
        "from",
        0.85,
        "notification",
    ),
    AutomationIndicator(
        r"alerts?@",
        "from",
        0.85,
        "alert",
    ),
    AutomationIndicator(
        r"updates?@",
        "from",
        0.8,
        "update",
    ),
    AutomationIndicator(
        r"automated?@",
        "from",
        0.9,
        "automated",
    ),
    AutomationIndicator(
        r"system@",
        "from",
        0.85,
        "system",
    ),
    AutomationIndicator(
        r"mailer[-_]?daemon@",
        "from",
        0.95,
        "system",
    ),
    # Subject line patterns
    AutomationIndicator(
        r"^\[?\s*(alert|notification|automated|system)\s*[:\]]?",
        "subject",
        0.8,
        "notification",
    ),
    AutomationIndicator(
        r"\[auto[- ]?generated\]",
        "subject",
        0.9,
        "automated",
    ),
    AutomationIndicator(
        r"^daily\s+(digest|report|summary)",
        "subject",
        0.85,
        "report",
    ),
    AutomationIndicator(
        r"^weekly\s+(digest|report|summary)",
        "subject",
        0.85,
        "report",
    ),
    AutomationIndicator(
        r"^monthly\s+(digest|report|summary)",
        "subject",
        0.85,
        "report",
    ),
    AutomationIndicator(
        r"scheduled\s+report",
        "subject",
        0.85,
        "report",
    ),
    # Body patterns
    AutomationIndicator(
        r"this\s+(is\s+an?\s+)?automated\s+(message|email|notification)",
        "body_preview",
        0.9,
        "automated",
    ),
    AutomationIndicator(
        r"do\s+not\s+reply\s+to\s+this\s+(email|message)",
        "body_preview",
        0.85,
        "no-reply",
    ),
    AutomationIndicator(
        r"this\s+(email|message)\s+(was\s+)?sent\s+(automatically|by\s+a\s+system)",
        "body_preview",
        0.85,
        "automated",
    ),
]


class AutomationSignal:
    """Automation signal detector.

    Detects automated/system-generated emails based on sender patterns,
    subject line indicators, and body content analysis.

    Attributes:
        indicators: List of automation indicators to check.
        _compiled_patterns: Cached compiled regex patterns.
    """

    def __init__(
        self,
        indicators: list[AutomationIndicator] | None = None,
    ) -> None:
        """Initialize automation signal detector.

        Args:
            indicators: Custom indicators. Uses defaults if not provided.
        """
        self.indicators = indicators or AUTOMATION_INDICATORS
        self._compiled_patterns: dict[str, re.Pattern[str]] = {}
        self._compile_patterns()

    @property
    def name(self) -> str:
        """Get signal name."""
        return "automation"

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
                        "Invalid automation pattern",
                        pattern=indicator.pattern,
                        error=str(e),
                    )

    def _get_field_value(self, message: EmailMessage, location: str) -> str:
        """Get the field value to check for a given location.

        Args:
            message: Email message.
            location: Field location identifier.

        Returns:
            String value to check.
        """
        if location == "from":
            if message.from_address:
                return f"{message.from_address.email} {message.from_address.name or ''}"
            return ""
        if location == "subject":
            return message.subject
        if location == "body_preview":
            return message.body_preview
        return ""

    @DBOS.step()
    async def detect(self, message: EmailMessage) -> list[SignalMatch]:
        """Detect automation signals in an email.

        Args:
            message: Email message to analyze.

        Returns:
            List of automation signal matches.
        """
        matches: list[SignalMatch] = []
        categories_found: set[str] = set()

        for indicator in self.indicators:
            compiled = self._compiled_patterns.get(indicator.pattern)
            if not compiled:
                continue

            field_value = self._get_field_value(message, indicator.location)
            if not field_value:
                continue

            match_result = compiled.search(field_value)
            if match_result:
                # Avoid duplicate categories
                if indicator.category in categories_found:
                    continue
                categories_found.add(indicator.category)

                match = SignalMatch(
                    signal_type="automation",
                    pattern=indicator.pattern,
                    location=indicator.location,
                    confidence=indicator.confidence,
                    metadata={
                        "category": indicator.category,
                        "matched_text": match_result.group(0),
                    },
                )
                matches.append(match)
                logger.debug(
                    "Automation match",
                    category=indicator.category,
                    location=indicator.location,
                    pattern=indicator.pattern,
                )

        return matches

    def get_aggregate_confidence(self, matches: list[SignalMatch]) -> float:
        """Calculate aggregate confidence from multiple matches.

        Uses a formula that increases confidence with more matches
        but caps at 0.99.

        Args:
            matches: List of signal matches.

        Returns:
            Aggregate confidence score.
        """
        if not matches:
            return 0.0

        # Start with highest individual confidence
        max_confidence = max(m.confidence for m in matches)

        # Boost for multiple matches (diminishing returns)
        match_boost = min(0.05 * (len(matches) - 1), 0.1)

        return min(max_confidence + match_boost, 0.99)
