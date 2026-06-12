"""Domain-based routing signal detector.

This module detects signals based on sender domain patterns,
routing emails to appropriate business buckets with high confidence.

The domain router is the highest-priority classifier - when a domain
match is found, it takes precedence over other signals for storage
bucket assignment. However, action buckets (URGENT, ACTION_REQUIRED)
can still overlay on domain-routed emails.

Example:
    >>> signal = DomainSignal()
    >>> matches = await signal.detect(message)
    >>> for match in matches:
    ...     print(f"{match.pattern} -> {match.metadata['bucket']}")
"""

import re
from dataclasses import dataclass
from typing import ClassVar


from mysa_mail.models.bucket import StorageBucket
from mysa_mail.models.classification import SignalMatch
from mysa_mail.models.email import EmailMessage
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class DomainPattern:
    """Domain pattern mapping to a storage bucket.

    Attributes:
        pattern: Regex pattern or exact domain to match.
        bucket: Target storage bucket.
        is_regex: Whether pattern is a regex.
        priority: Pattern priority (lower = higher).
        confidence: Confidence score for this pattern match.
    """

    pattern: str
    bucket: StorageBucket
    is_regex: bool = False
    priority: int = 100
    confidence: float = 0.95


# =============================================================================
# HARD-CODED BUSINESS DOMAIN ROUTING RULES
# =============================================================================
# These are the canonical domain-to-bucket mappings for business emails.
# Exact domain matches get confidence=1.0, regex patterns get 0.95.
# Priority determines evaluation order (lower = checked first).

BUSINESS_DOMAIN_PATTERNS: list[DomainPattern] = [
    # -------------------------------------------------------------------------
    # Work Primary - Primary business domain
    # -------------------------------------------------------------------------
    DomainPattern(
        pattern="primary.example.com",
        bucket=StorageBucket.WORK_PRIMARY,
        is_regex=False,
        priority=1,
        confidence=1.0,  # Exact match = full confidence
    ),
    DomainPattern(
        pattern=r".*\.primary\.example\.com$",
        bucket=StorageBucket.WORK_PRIMARY,
        is_regex=True,
        priority=5,
        confidence=0.95,
    ),
    # -------------------------------------------------------------------------
    # Work Brand A - Nail salon franchise
    # -------------------------------------------------------------------------
    DomainPattern(
        pattern="branda-nails.example.com",
        bucket=StorageBucket.WORK_BRAND_A,
        is_regex=False,
        priority=1,
        confidence=1.0,
    ),
    DomainPattern(
        pattern=r".*\.work_brand_anails\.com$",
        bucket=StorageBucket.WORK_BRAND_A,
        is_regex=True,
        priority=5,
        confidence=0.95,
    ),
    # Legacy domain patterns
    DomainPattern(
        pattern="branda.example.com",
        bucket=StorageBucket.WORK_BRAND_A,
        is_regex=False,
        priority=2,
        confidence=1.0,
    ),
    DomainPattern(
        pattern="branda-modern.example.com",
        bucket=StorageBucket.WORK_BRAND_A,
        is_regex=False,
        priority=2,
        confidence=1.0,
    ),
    DomainPattern(
        pattern="branda-bar.example.com",
        bucket=StorageBucket.WORK_BRAND_A,
        is_regex=False,
        priority=2,
        confidence=1.0,
    ),
    # Vendor A - Work Brand A management company
    DomainPattern(
        pattern="branda-vendor.example.com",
        bucket=StorageBucket.WORK_BRAND_A,
        is_regex=False,
        priority=2,
        confidence=1.0,
    ),
    DomainPattern(
        pattern=r".*\.branda-vendor\.com$",
        bucket=StorageBucket.WORK_BRAND_A,
        is_regex=True,
        priority=5,
        confidence=0.95,
    ),
    # Manage Infinity - IT consultants for Work Brand A
    DomainPattern(
        pattern="branda-mgr.example.com",
        bucket=StorageBucket.WORK_BRAND_A,
        is_regex=False,
        priority=3,
        confidence=0.95,
    ),
    # -------------------------------------------------------------------------
    # Work Brand B - Lash studio franchise
    # -------------------------------------------------------------------------
    DomainPattern(
        pattern="brandb.example.com",
        bucket=StorageBucket.WORK_BRAND_B,
        is_regex=False,
        priority=1,
        confidence=1.0,
    ),
    DomainPattern(
        pattern=r".*\.brandb\.example\.com$",
        bucket=StorageBucket.WORK_BRAND_B,
        is_regex=True,
        priority=5,
        confidence=0.95,
    ),
    # -------------------------------------------------------------------------
    # Work Brand C - Barbershop franchise
    # -------------------------------------------------------------------------
    DomainPattern(
        pattern="brandc.example.co",
        bucket=StorageBucket.WORK_BRAND_C,
        is_regex=False,
        priority=1,
        confidence=1.0,
    ),
    DomainPattern(
        pattern="brandc-cuts.example.com",
        bucket=StorageBucket.WORK_BRAND_C,
        is_regex=False,
        priority=2,
        confidence=1.0,
    ),
    DomainPattern(
        pattern=r".*\.work_brand_c\.co$",
        bucket=StorageBucket.WORK_BRAND_C,
        is_regex=True,
        priority=5,
        confidence=0.95,
    ),
    DomainPattern(
        pattern=r".*\.work_brand_ccuts\.com$",
        bucket=StorageBucket.WORK_BRAND_C,
        is_regex=True,
        priority=5,
        confidence=0.95,
    ),
]


class DomainSignal:
    """Domain-based routing signal detector.

    Analyzes sender domains to route emails to appropriate business
    buckets based on configured patterns. This is the highest-priority
    classifier for storage bucket assignment.

    Key behaviors:
    - Exact domain matches return confidence=1.0
    - Regex patterns return confidence=0.95
    - Only the highest-priority match is returned (no duplicates)
    - Action buckets (URGENT, ACTION_REQUIRED) can still overlay

    Attributes:
        patterns: List of domain patterns to match.
        _compiled_patterns: Cached compiled regex patterns.
    """

    # Class-level pattern storage for business domains
    BUSINESS_PATTERNS: ClassVar[list[DomainPattern]] = BUSINESS_DOMAIN_PATTERNS

    def __init__(
        self,
        patterns: list[DomainPattern] | None = None,
        include_business_patterns: bool = True,
    ) -> None:
        """Initialize domain signal detector.

        Args:
            patterns: Custom patterns to add. If None, only business patterns used.
            include_business_patterns: Whether to include hard-coded business patterns.
        """
        self.patterns: list[DomainPattern] = []

        # Always include business patterns by default
        if include_business_patterns:
            self.patterns.extend(self.BUSINESS_PATTERNS)

        # Add any custom patterns
        if patterns:
            self.patterns.extend(patterns)

        self._compiled_patterns: dict[str, re.Pattern[str]] = {}
        self._compile_patterns()

    @property
    def name(self) -> str:
        """Get signal name."""
        return "domain"

    def _compile_patterns(self) -> None:
        """Pre-compile regex patterns for efficiency."""
        for pattern in self.patterns:
            if pattern.is_regex and pattern.pattern not in self._compiled_patterns:
                try:
                    self._compiled_patterns[pattern.pattern] = re.compile(
                        pattern.pattern,
                        re.IGNORECASE,
                    )
                except re.error as e:
                    logger.warning(
                        "Invalid regex pattern",
                        pattern=pattern.pattern,
                        error=str(e),
                    )

    def _match_pattern(self, domain: str, pattern: DomainPattern) -> bool:
        """Check if domain matches pattern.

        Args:
            domain: Domain to check (already lowercase).
            pattern: Pattern to match against.

        Returns:
            True if domain matches.
        """
        if pattern.is_regex:
            compiled = self._compiled_patterns.get(pattern.pattern)
            if compiled:
                return bool(compiled.match(domain))
            return False
        # Exact match (case-insensitive)
        return domain == pattern.pattern.lower()

    async def detect(self, message: EmailMessage) -> list[SignalMatch]:
        """Detect domain-based routing signals.

        This method checks the sender's domain against all configured patterns
        and returns a match if found. Only the highest-priority match is returned.

        Note: Even when a domain match is found, action buckets (URGENT,
        ACTION_REQUIRED, etc.) can still be applied by other classifiers.
        The domain signal only determines the storage bucket.

        Args:
            message: Email message to analyze.

        Returns:
            List containing at most one SignalMatch for the best domain match.
        """
        matches: list[SignalMatch] = []
        sender_domain = message.sender_domain

        if not sender_domain:
            logger.debug("No sender domain to check", message_id=message.id)
            return matches

        # Normalize domain
        sender_domain = sender_domain.lower()

        # Sort patterns by priority (lower = higher priority)
        sorted_patterns = sorted(self.patterns, key=lambda p: p.priority)

        for pattern in sorted_patterns:
            if self._match_pattern(sender_domain, pattern):
                match = SignalMatch(
                    signal_type="domain",
                    pattern=pattern.pattern,
                    location="from_address",
                    confidence=pattern.confidence,
                    metadata={
                        "bucket": pattern.bucket.value,
                        "bucket_name": pattern.bucket.display_name,
                        "sender_domain": sender_domain,
                        "is_exact_match": not pattern.is_regex,
                        "allows_action_overlay": True,  # Action buckets can still apply
                    },
                )
                matches.append(match)

                logger.info(
                    "Domain match found",
                    domain=sender_domain,
                    pattern=pattern.pattern,
                    bucket=pattern.bucket.value,
                    confidence=pattern.confidence,
                    message_id=message.id,
                )

                # Only return the highest-priority match
                break

        return matches

    def add_pattern(self, pattern: DomainPattern) -> None:
        """Add a new domain pattern dynamically.

        Args:
            pattern: Pattern to add.
        """
        self.patterns.append(pattern)
        if pattern.is_regex:
            self._compile_patterns()
        logger.info(
            "Added domain pattern",
            pattern=pattern.pattern,
            bucket=pattern.bucket.value,
        )

    def remove_pattern(self, pattern_str: str) -> bool:
        """Remove a pattern by its pattern string.

        Args:
            pattern_str: Pattern string to remove.

        Returns:
            True if pattern was found and removed.
        """
        original_len = len(self.patterns)
        self.patterns = [p for p in self.patterns if p.pattern != pattern_str]
        removed = len(self.patterns) < original_len
        if removed:
            logger.info("Removed domain pattern", pattern=pattern_str)
        return removed

    def get_patterns_for_bucket(self, bucket: StorageBucket) -> list[DomainPattern]:
        """Get all patterns routing to a specific bucket.

        Args:
            bucket: Target bucket.

        Returns:
            List of patterns for this bucket.
        """
        return [p for p in self.patterns if p.bucket == bucket]

    def get_bucket_for_domain(self, domain: str) -> StorageBucket | None:
        """Quick lookup: get bucket for a domain without creating SignalMatch.

        Args:
            domain: Domain to check.

        Returns:
            StorageBucket if match found, None otherwise.
        """
        domain = domain.lower()
        sorted_patterns = sorted(self.patterns, key=lambda p: p.priority)

        for pattern in sorted_patterns:
            if self._match_pattern(domain, pattern):
                return pattern.bucket
        return None

    @classmethod
    def get_business_domains(cls) -> dict[str, StorageBucket]:
        """Get mapping of primary business domains to buckets.

        Returns:
            Dictionary of domain -> bucket for exact matches only.
        """
        return {p.pattern: p.bucket for p in cls.BUSINESS_PATTERNS if not p.is_regex}
