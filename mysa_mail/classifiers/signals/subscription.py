"""Subscription/newsletter signal detector.

This module detects signals indicating newsletter and subscription emails,
including marketing emails, promotional content, and regular mailings.

Example:
    >>> signal = SubscriptionSignal()
    >>> matches = await signal.detect(message)
    >>> if matches:
    ...     print("Newsletter/subscription detected")
"""

import re
from dataclasses import dataclass

from dbos import DBOS

from mysa_mail.models.classification import SignalMatch
from mysa_mail.models.email import EmailMessage
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class SubscriptionIndicator:
    """Indicator pattern for subscription detection.

    Attributes:
        pattern: Regex pattern to match.
        location: Where to look (subject, from, body_preview).
        confidence: Base confidence for this indicator.
        category: Type of subscription (newsletter, marketing, transactional).
    """

    pattern: str
    location: str
    confidence: float
    category: str


# Common subscription/newsletter indicators
SUBSCRIPTION_INDICATORS: list[SubscriptionIndicator] = [
    # Unsubscribe patterns in body
    SubscriptionIndicator(
        r"unsubscribe",
        "body_preview",
        0.85,
        "newsletter",
    ),
    SubscriptionIndicator(
        r"opt[- ]?out",
        "body_preview",
        0.8,
        "newsletter",
    ),
    SubscriptionIndicator(
        r"manage\s+(your\s+)?subscription",
        "body_preview",
        0.85,
        "newsletter",
    ),
    SubscriptionIndicator(
        r"email\s+preferences",
        "body_preview",
        0.8,
        "newsletter",
    ),
    SubscriptionIndicator(
        r"update\s+(your\s+)?preferences",
        "body_preview",
        0.75,
        "newsletter",
    ),
    # Newsletter patterns in sender
    SubscriptionIndicator(
        r"newsletter@",
        "from",
        0.9,
        "newsletter",
    ),
    SubscriptionIndicator(
        r"news@",
        "from",
        0.8,
        "newsletter",
    ),
    SubscriptionIndicator(
        r"digest@",
        "from",
        0.85,
        "newsletter",
    ),
    SubscriptionIndicator(
        r"weekly@",
        "from",
        0.85,
        "newsletter",
    ),
    SubscriptionIndicator(
        r"daily@",
        "from",
        0.85,
        "newsletter",
    ),
    # Marketing patterns
    SubscriptionIndicator(
        r"marketing@",
        "from",
        0.9,
        "marketing",
    ),
    SubscriptionIndicator(
        r"promo(tions?)?@",
        "from",
        0.9,
        "marketing",
    ),
    SubscriptionIndicator(
        r"offers?@",
        "from",
        0.85,
        "marketing",
    ),
    SubscriptionIndicator(
        r"deals@",
        "from",
        0.85,
        "marketing",
    ),
    # Subject patterns
    SubscriptionIndicator(
        r"^\[?newsletter\]?",
        "subject",
        0.9,
        "newsletter",
    ),
    SubscriptionIndicator(
        r"weekly\s+(update|roundup|digest)",
        "subject",
        0.85,
        "newsletter",
    ),
    SubscriptionIndicator(
        r"daily\s+(update|roundup|digest|brief)",
        "subject",
        0.85,
        "newsletter",
    ),
    SubscriptionIndicator(
        r"\bsale\b|\bdiscount\b|\boff\b.*%",
        "subject",
        0.75,
        "marketing",
    ),
    SubscriptionIndicator(
        r"special\s+offer",
        "subject",
        0.8,
        "marketing",
    ),
    SubscriptionIndicator(
        r"limited\s+time",
        "subject",
        0.75,
        "marketing",
    ),
    # Bulk mail indicators
    SubscriptionIndicator(
        r"bulk@",
        "from",
        0.85,
        "bulk",
    ),
    SubscriptionIndicator(
        r"mass[-_]?mail@",
        "from",
        0.9,
        "bulk",
    ),
]

# Known newsletter/subscription domains
KNOWN_SUBSCRIPTION_DOMAINS: set[str] = {
    "substack.com",
    "beehiiv.com",
    "mailchimp.com",
    "constantcontact.com",
    "sendinblue.com",
    "hubspot.com",
    "mailerlite.com",
    "convertkit.com",
    "buttondown.email",
    "revue.co",
    "getrevue.co",
    "campaignmonitor.com",
    "drip.com",
    "activecampaign.com",
    "aweber.com",
    "sendgrid.net",
    "sparkpost.com",
    "postmarkapp.com",
    "klaviyo.com",
    "braze.com",
}


class SubscriptionSignal:
    """Subscription/newsletter signal detector.

    Detects newsletter and marketing emails based on sender patterns,
    content indicators, and known subscription service domains.

    Attributes:
        indicators: List of subscription indicators to check.
        known_domains: Set of known subscription service domains.
        _compiled_patterns: Cached compiled regex patterns.
    """

    def __init__(
        self,
        indicators: list[SubscriptionIndicator] | None = None,
        known_domains: set[str] | None = None,
    ) -> None:
        """Initialize subscription signal detector.

        Args:
            indicators: Custom indicators. Uses defaults if not provided.
            known_domains: Known subscription domains. Uses defaults if not provided.
        """
        self.indicators = indicators or SUBSCRIPTION_INDICATORS
        self.known_domains = known_domains or KNOWN_SUBSCRIPTION_DOMAINS
        self._compiled_patterns: dict[str, re.Pattern[str]] = {}
        self._compile_patterns()

    @property
    def name(self) -> str:
        """Get signal name."""
        return "subscription"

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
                        "Invalid subscription pattern",
                        pattern=indicator.pattern,
                        error=str(e),
                    )

    def _get_field_value(self, message: EmailMessage, location: str) -> str:
        """Get the field value to check for a given location."""
        if location == "from":
            if message.from_address:
                return message.from_address.email
            return ""
        if location == "subject":
            return message.subject
        if location == "body_preview":
            return message.body_preview
        return ""

    def _check_known_domain(self, message: EmailMessage) -> SignalMatch | None:
        """Check if sender domain is a known subscription service.

        Args:
            message: Email message to check.

        Returns:
            SignalMatch if known domain found, None otherwise.
        """
        sender_domain = message.sender_domain
        if not sender_domain:
            return None

        # Check direct match
        if sender_domain in self.known_domains:
            return SignalMatch(
                signal_type="subscription",
                pattern=f"known_domain:{sender_domain}",
                location="from_address",
                confidence=0.9,
                metadata={
                    "category": "newsletter_platform",
                    "domain": sender_domain,
                },
            )

        # Check subdomain match (e.g., mail.beehiiv.com)
        for known_domain in self.known_domains:
            if sender_domain.endswith(f".{known_domain}"):
                return SignalMatch(
                    signal_type="subscription",
                    pattern=f"known_domain:{known_domain}",
                    location="from_address",
                    confidence=0.85,
                    metadata={
                        "category": "newsletter_platform",
                        "domain": sender_domain,
                        "parent_domain": known_domain,
                    },
                )

        return None

    @DBOS.step()
    async def detect(self, message: EmailMessage) -> list[SignalMatch]:
        """Detect subscription/newsletter signals in an email.

        Args:
            message: Email message to analyze.

        Returns:
            List of subscription signal matches.
        """
        matches: list[SignalMatch] = []

        # Check known domains first
        domain_match = self._check_known_domain(message)
        if domain_match:
            matches.append(domain_match)
            logger.debug(
                "Known subscription domain",
                domain=message.sender_domain,
            )

        # Check pattern indicators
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
                # Avoid duplicate categories per location
                key = f"{indicator.category}:{indicator.location}"
                if key in categories_found:
                    continue
                categories_found.add(key)

                match = SignalMatch(
                    signal_type="subscription",
                    pattern=indicator.pattern,
                    location=indicator.location,
                    confidence=indicator.confidence,
                    metadata={
                        "category": indicator.category,
                        "matched_text": match_result.group(0),
                    },
                )
                matches.append(match)

        if matches:
            logger.debug(
                "Subscription signals detected",
                count=len(matches),
                categories=list(categories_found),
            )

        return matches

    def is_likely_subscription(self, matches: list[SignalMatch]) -> bool:
        """Determine if email is likely a subscription based on matches.

        Requires multiple signals or a high-confidence single signal.

        Args:
            matches: List of signal matches.

        Returns:
            True if likely a subscription email.
        """
        if not matches:
            return False

        # Multiple matches = high likelihood
        if len(matches) >= 2:
            return True

        # Single high-confidence match
        return any(m.confidence >= 0.85 for m in matches)
