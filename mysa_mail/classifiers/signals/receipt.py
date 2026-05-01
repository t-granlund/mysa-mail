"""Receipt/invoice signal detector.

This module detects signals indicating receipts, invoices, order
confirmations, and other financial transaction emails.

Example:
    >>> signal = ReceiptSignal()
    >>> matches = await signal.detect(message)
    >>> if matches:
    ...     print("Receipt/invoice detected")
"""

import re
from dataclasses import dataclass
from enum import StrEnum, auto

from dbos import DBOS

from mysa_mail.models.classification import SignalMatch
from mysa_mail.models.email import EmailMessage
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class ReceiptType(StrEnum):
    """Types of receipts/invoices detected."""

    RECEIPT = auto()
    INVOICE = auto()
    ORDER_CONFIRMATION = auto()
    SHIPPING_NOTIFICATION = auto()
    PAYMENT_CONFIRMATION = auto()
    REFUND = auto()
    STATEMENT = auto()


@dataclass(frozen=True)
class ReceiptIndicator:
    """Indicator pattern for receipt detection.

    Attributes:
        pattern: Regex pattern to match.
        location: Where to look (subject, from, body_preview).
        confidence: Base confidence for this indicator.
        receipt_type: Type of receipt indicated.
    """

    pattern: str
    location: str
    confidence: float
    receipt_type: ReceiptType


# Receipt/invoice indicators
RECEIPT_INDICATORS: list[ReceiptIndicator] = [
    # Receipt patterns
    ReceiptIndicator(
        r"(your\s+)?receipt\s+(from|for)",
        "subject",
        0.9,
        ReceiptType.RECEIPT,
    ),
    ReceiptIndicator(
        r"receipt\s*#\s*[A-Z0-9-]+",
        "subject",
        0.9,
        ReceiptType.RECEIPT,
    ),
    ReceiptIndicator(
        r"here('s|\s+is)\s+your\s+receipt",
        "body_preview",
        0.9,
        ReceiptType.RECEIPT,
    ),
    ReceiptIndicator(
        r"receipt@",
        "from",
        0.85,
        ReceiptType.RECEIPT,
    ),
    ReceiptIndicator(
        r"receipts@",
        "from",
        0.85,
        ReceiptType.RECEIPT,
    ),
    # Invoice patterns
    ReceiptIndicator(
        r"invoice\s*#?\s*[A-Z0-9-]+",
        "subject",
        0.9,
        ReceiptType.INVOICE,
    ),
    ReceiptIndicator(
        r"(your\s+)?invoice\s+(from|for|is)",
        "subject",
        0.9,
        ReceiptType.INVOICE,
    ),
    ReceiptIndicator(
        r"new\s+invoice",
        "subject",
        0.85,
        ReceiptType.INVOICE,
    ),
    ReceiptIndicator(
        r"invoice@",
        "from",
        0.85,
        ReceiptType.INVOICE,
    ),
    ReceiptIndicator(
        r"invoices@",
        "from",
        0.85,
        ReceiptType.INVOICE,
    ),
    ReceiptIndicator(
        r"billing@",
        "from",
        0.75,
        ReceiptType.INVOICE,
    ),
    # Order confirmation patterns
    ReceiptIndicator(
        r"order\s+(confirmation|confirmed)",
        "subject",
        0.9,
        ReceiptType.ORDER_CONFIRMATION,
    ),
    ReceiptIndicator(
        r"(your\s+)?order\s*#?\s*[A-Z0-9-]+",
        "subject",
        0.85,
        ReceiptType.ORDER_CONFIRMATION,
    ),
    ReceiptIndicator(
        r"thank\s+you\s+for\s+(your\s+)?(order|purchase)",
        "subject",
        0.85,
        ReceiptType.ORDER_CONFIRMATION,
    ),
    ReceiptIndicator(
        r"order@",
        "from",
        0.8,
        ReceiptType.ORDER_CONFIRMATION,
    ),
    ReceiptIndicator(
        r"orders@",
        "from",
        0.8,
        ReceiptType.ORDER_CONFIRMATION,
    ),
    # Shipping notifications
    ReceiptIndicator(
        r"(your\s+)?(order|package)\s+(has\s+)?(shipped|is\s+on\s+its\s+way)",
        "subject",
        0.9,
        ReceiptType.SHIPPING_NOTIFICATION,
    ),
    ReceiptIndicator(
        r"shipping\s+(confirmation|notification|update)",
        "subject",
        0.9,
        ReceiptType.SHIPPING_NOTIFICATION,
    ),
    ReceiptIndicator(
        r"tracking\s+(number|info)",
        "subject",
        0.85,
        ReceiptType.SHIPPING_NOTIFICATION,
    ),
    ReceiptIndicator(
        r"delivery\s+(confirmation|update)",
        "subject",
        0.85,
        ReceiptType.SHIPPING_NOTIFICATION,
    ),
    ReceiptIndicator(
        r"shipping@",
        "from",
        0.85,
        ReceiptType.SHIPPING_NOTIFICATION,
    ),
    # Payment confirmation
    ReceiptIndicator(
        r"payment\s+(confirmation|confirmed|received)",
        "subject",
        0.9,
        ReceiptType.PAYMENT_CONFIRMATION,
    ),
    ReceiptIndicator(
        r"(your\s+)?payment\s+(of\s+)?\$[\d,.]+",
        "subject",
        0.85,
        ReceiptType.PAYMENT_CONFIRMATION,
    ),
    ReceiptIndicator(
        r"payment@",
        "from",
        0.8,
        ReceiptType.PAYMENT_CONFIRMATION,
    ),
    ReceiptIndicator(
        r"payments@",
        "from",
        0.8,
        ReceiptType.PAYMENT_CONFIRMATION,
    ),
    # Refund patterns
    ReceiptIndicator(
        r"refund\s+(confirmation|processed|issued)",
        "subject",
        0.9,
        ReceiptType.REFUND,
    ),
    ReceiptIndicator(
        r"(your\s+)?refund\s+(of\s+)?\$[\d,.]+",
        "subject",
        0.85,
        ReceiptType.REFUND,
    ),
    # Statement patterns
    ReceiptIndicator(
        r"(your\s+)?(monthly|quarterly|annual)?\s*statement",
        "subject",
        0.85,
        ReceiptType.STATEMENT,
    ),
    ReceiptIndicator(
        r"account\s+statement",
        "subject",
        0.85,
        ReceiptType.STATEMENT,
    ),
    ReceiptIndicator(
        r"statements@",
        "from",
        0.8,
        ReceiptType.STATEMENT,
    ),
    # Amount patterns (boost confidence when amount present)
    ReceiptIndicator(
        r"(total|amount|charged)[:=]?\s*\$[\d,.]+",
        "body_preview",
        0.7,
        ReceiptType.RECEIPT,
    ),
]

# Known receipt/transaction senders
KNOWN_RECEIPT_DOMAINS: set[str] = {
    "paypal.com",
    "venmo.com",
    "square.com",
    "stripe.com",
    "squareup.com",
    "intuit.com",
    "quickbooks.com",
    "bill.com",
    "freshbooks.com",
    "wave.com",
    "xero.com",
    "zelle.com",
    # Corporate expense/card platforms
    "ramp.com",
    "brex.com",
    "divvy.com",
    "expensify.com",
    "concur.com",
}


class ReceiptSignal:
    """Receipt/invoice signal detector.

    Detects receipts, invoices, and other financial transaction emails
    based on subject patterns, sender patterns, and body content.

    Attributes:
        indicators: List of receipt indicators to check.
        known_domains: Set of known receipt-sending domains.
        _compiled_patterns: Cached compiled regex patterns.
    """

    def __init__(
        self,
        indicators: list[ReceiptIndicator] | None = None,
        known_domains: set[str] | None = None,
    ) -> None:
        """Initialize receipt signal detector.

        Args:
            indicators: Custom indicators. Uses defaults if not provided.
            known_domains: Known receipt domains. Uses defaults if not provided.
        """
        self.indicators = indicators or RECEIPT_INDICATORS
        self.known_domains = known_domains or KNOWN_RECEIPT_DOMAINS
        self._compiled_patterns: dict[str, re.Pattern[str]] = {}
        self._compile_patterns()

    @property
    def name(self) -> str:
        """Get signal name."""
        return "receipt"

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
                        "Invalid receipt pattern",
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
        """Check if sender is a known receipt/payment domain.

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
                signal_type="receipt",
                pattern=f"known_domain:{sender_domain}",
                location="from_address",
                confidence=0.85,
                metadata={
                    "receipt_type": ReceiptType.PAYMENT_CONFIRMATION.value,
                    "domain": sender_domain,
                },
            )

        # Check subdomain match
        for known_domain in self.known_domains:
            if sender_domain.endswith(f".{known_domain}"):
                return SignalMatch(
                    signal_type="receipt",
                    pattern=f"known_domain:{known_domain}",
                    location="from_address",
                    confidence=0.8,
                    metadata={
                        "receipt_type": ReceiptType.PAYMENT_CONFIRMATION.value,
                        "domain": sender_domain,
                        "parent_domain": known_domain,
                    },
                )

        return None

    @DBOS.step()
    async def detect(self, message: EmailMessage) -> list[SignalMatch]:
        """Detect receipt/invoice signals in an email.

        Args:
            message: Email message to analyze.

        Returns:
            List of receipt signal matches.
        """
        matches: list[SignalMatch] = []

        # Check known payment domains first
        domain_match = self._check_known_domain(message)
        if domain_match:
            matches.append(domain_match)

        # Check pattern indicators
        receipt_types_found: set[ReceiptType] = set()
        for indicator in self.indicators:
            compiled = self._compiled_patterns.get(indicator.pattern)
            if not compiled:
                continue

            field_value = self._get_field_value(message, indicator.location)
            if not field_value:
                continue

            match_result = compiled.search(field_value)
            if match_result:
                # Allow multiple types but limit per type
                if indicator.receipt_type in receipt_types_found:
                    continue
                receipt_types_found.add(indicator.receipt_type)

                match = SignalMatch(
                    signal_type="receipt",
                    pattern=indicator.pattern,
                    location=indicator.location,
                    confidence=indicator.confidence,
                    metadata={
                        "receipt_type": indicator.receipt_type.value,
                        "matched_text": match_result.group(0),
                    },
                )
                matches.append(match)

        if matches:
            logger.debug(
                "Receipt signals detected",
                count=len(matches),
                receipt_types=[rt.value for rt in receipt_types_found],
            )

        return matches

    def get_primary_receipt_type(self, matches: list[SignalMatch]) -> ReceiptType | None:
        """Determine the primary receipt type from matches.

        Uses highest confidence match to determine type.

        Args:
            matches: List of signal matches.

        Returns:
            Primary ReceiptType or None if no matches.
        """
        if not matches:
            return None

        # Sort by confidence (descending) and return first type
        sorted_matches = sorted(matches, key=lambda m: m.confidence, reverse=True)
        receipt_type_str = sorted_matches[0].metadata.get("receipt_type")

        if receipt_type_str:
            try:
                return ReceiptType(receipt_type_str)
            except ValueError:
                pass

        return None
