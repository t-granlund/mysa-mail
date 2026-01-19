"""Classification orchestrator for email processing.

This module coordinates multiple signal detectors to produce a final
classification decision for each email. It aggregates signals, applies
rules, and determines the appropriate bucket assignment.

Example:
    >>> orchestrator = ClassificationOrchestrator()
    >>> result = await orchestrator.classify(message)
    >>> print(f"Bucket: {result.storage_bucket}")
    >>> print(f"Actions: {result.action_buckets}")
"""

from dataclasses import dataclass, field

from mysa_mail.classifiers.signals.actionability import ActionabilitySignal
from mysa_mail.classifiers.signals.automation import AutomationSignal
from mysa_mail.classifiers.signals.domain import DomainSignal
from mysa_mail.classifiers.signals.receipt import ReceiptSignal
from mysa_mail.classifiers.signals.subscription import SubscriptionSignal
from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.classification import (
    ClassificationBatch,
    ClassificationResult,
    ReasonCode,
    SignalMatch,
)
from mysa_mail.models.email import EmailMessage
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class SignalAggregation:
    """Aggregated signals from all detectors.

    Attributes:
        domain_signals: Signals from domain detector.
        automation_signals: Signals from automation detector.
        subscription_signals: Signals from subscription detector.
        actionability_signals: Signals from actionability detector.
        receipt_signals: Signals from receipt detector.
    """

    domain_signals: list[SignalMatch] = field(default_factory=list)
    automation_signals: list[SignalMatch] = field(default_factory=list)
    subscription_signals: list[SignalMatch] = field(default_factory=list)
    actionability_signals: list[SignalMatch] = field(default_factory=list)
    receipt_signals: list[SignalMatch] = field(default_factory=list)

    @property
    def all_signals(self) -> list[SignalMatch]:
        """Get all signals as a flat list."""
        return (
            self.domain_signals
            + self.automation_signals
            + self.subscription_signals
            + self.actionability_signals
            + self.receipt_signals
        )

    @property
    def has_domain_match(self) -> bool:
        """Check if domain routing match exists."""
        return len(self.domain_signals) > 0

    @property
    def is_automation(self) -> bool:
        """Check if detected as automated email."""
        return len(self.automation_signals) >= 1

    @property
    def is_subscription(self) -> bool:
        """Check if detected as subscription/newsletter."""
        return len(self.subscription_signals) >= 2 or any(
            s.confidence >= 0.85 for s in self.subscription_signals
        )

    @property
    def is_receipt(self) -> bool:
        """Check if detected as receipt/invoice."""
        return len(self.receipt_signals) >= 1 and any(
            s.confidence >= 0.8 for s in self.receipt_signals
        )

    @property
    def requires_action(self) -> bool:
        """Check if action is required."""
        return len(self.actionability_signals) >= 1 and any(
            s.confidence >= 0.75 for s in self.actionability_signals
        )


class ClassificationOrchestrator:
    """Orchestrates email classification using multiple signal detectors.

    Coordinates all signal detectors, aggregates their outputs, and
    applies classification logic to determine bucket assignments.

    Attributes:
        domain_signal: Domain-based routing detector.
        automation_signal: Automation detection.
        subscription_signal: Subscription/newsletter detection.
        actionability_signal: Action requirement detection.
        receipt_signal: Receipt/invoice detection.
    """

    def __init__(self) -> None:
        """Initialize orchestrator with all signal detectors."""
        self.domain_signal = DomainSignal()
        self.automation_signal = AutomationSignal()
        self.subscription_signal = SubscriptionSignal()
        self.actionability_signal = ActionabilitySignal()
        self.receipt_signal = ReceiptSignal()

    async def _gather_signals(self, message: EmailMessage) -> SignalAggregation:
        """Gather signals from all detectors.

        Args:
            message: Email message to analyze.

        Returns:
            SignalAggregation with all detected signals.
        """
        # Run all detectors (could be parallelized with asyncio.gather)
        domain_signals = await self.domain_signal.detect(message)
        automation_signals = await self.automation_signal.detect(message)
        subscription_signals = await self.subscription_signal.detect(message)
        actionability_signals = await self.actionability_signal.detect(message)
        receipt_signals = await self.receipt_signal.detect(message)

        return SignalAggregation(
            domain_signals=domain_signals,
            automation_signals=automation_signals,
            subscription_signals=subscription_signals,
            actionability_signals=actionability_signals,
            receipt_signals=receipt_signals,
        )

    def _determine_storage_bucket(
        self,
        signals: SignalAggregation,
    ) -> tuple[StorageBucket, ReasonCode]:
        """Determine storage bucket based on aggregated signals.

        Priority order:
        1. Domain-based routing (highest priority)
        2. Receipt/invoice detection
        3. Subscription detection
        4. Automation detection
        5. Default to ARCHIVE

        Args:
            signals: Aggregated signals from all detectors.

        Returns:
            Tuple of (StorageBucket, ReasonCode).
        """
        # Priority 1: Domain-based routing
        if signals.has_domain_match:
            domain_signal = signals.domain_signals[0]
            bucket_value = domain_signal.metadata.get("bucket", "")
            try:
                bucket = StorageBucket(bucket_value)
                return bucket, ReasonCode.DOMAIN_BUCKET
            except ValueError:
                pass

        # Priority 2: Receipt/Invoice
        if signals.is_receipt:
            return StorageBucket.RECEIPTS_INVOICES, ReasonCode.RECEIPT_SIGNAL

        # Priority 3: Subscription
        if signals.is_subscription:
            return StorageBucket.SUBSCRIPTIONS_REVIEW, ReasonCode.SUBSCRIPTION_SIGNAL

        # Priority 4: Automation
        if signals.is_automation:
            # Determine if low priority or needs review
            high_confidence_automation = any(
                s.confidence >= 0.85 for s in signals.automation_signals
            )
            if high_confidence_automation and not signals.requires_action:
                return StorageBucket.AUTOMATIONS_LOW_PRIORITY, ReasonCode.AUTOMATION_SIGNAL
            return StorageBucket.AUTOMATIONS_NEEDS_REVIEW, ReasonCode.AUTOMATION_SIGNAL

        # Default: Archive
        return StorageBucket.ARCHIVE, ReasonCode.REFERENCE_SIGNAL

    def _determine_action_buckets(
        self,
        signals: SignalAggregation,
    ) -> tuple[list[ActionBucket], list[ReasonCode]]:
        """Determine action buckets based on signals.

        Args:
            signals: Aggregated signals from all detectors.

        Returns:
            Tuple of (action buckets list, reason codes list).
        """
        action_buckets: list[ActionBucket] = []
        reason_codes: list[ReasonCode] = []

        if not signals.actionability_signals:
            # No action required - FYI
            action_buckets.append(ActionBucket.FYI)
            return action_buckets, reason_codes

        # Check for urgency
        for sig in signals.actionability_signals:
            action_type = sig.metadata.get("action_type", "")

            if action_type == "time_sensitive":
                if ActionBucket.URGENT not in action_buckets:
                    action_buckets.append(ActionBucket.URGENT)
                    reason_codes.append(ReasonCode.TIME_SENSITIVE)

            elif action_type in {"direct_request", "response_required", "review_required"}:
                if ActionBucket.ACTION_REQUIRED not in action_buckets:
                    action_buckets.append(ActionBucket.ACTION_REQUIRED)
                    reason_codes.append(ReasonCode.DIRECT_REQUEST)

            elif action_type == "approval_needed":
                if ActionBucket.ACTION_REQUIRED not in action_buckets:
                    action_buckets.append(ActionBucket.ACTION_REQUIRED)
                    reason_codes.append(ReasonCode.APPROVAL_REQUIRED)

            elif action_type == "deadline":
                if ActionBucket.URGENT not in action_buckets:
                    action_buckets.append(ActionBucket.URGENT)
                    reason_codes.append(ReasonCode.TIME_SENSITIVE)

        # If we found actionability but no specific bucket, use READ_LATER
        if not action_buckets:
            action_buckets.append(ActionBucket.READ_LATER)

        return action_buckets, reason_codes

    def _calculate_confidence(
        self,
        signals: SignalAggregation,
        storage_bucket: StorageBucket,
    ) -> float:
        """Calculate overall classification confidence.

        Args:
            signals: Aggregated signals.
            storage_bucket: Determined storage bucket.

        Returns:
            Confidence score between 0.0 and 1.0.
        """
        # Start with base confidence
        confidence = 0.5

        # Domain match = high confidence
        if signals.has_domain_match:
            confidence = max(confidence, signals.domain_signals[0].confidence)

        # Multiple signal types agreeing = higher confidence
        signal_type_count = sum(
            [
                1 if signals.domain_signals else 0,
                1 if signals.automation_signals else 0,
                1 if signals.subscription_signals else 0,
                1 if signals.receipt_signals else 0,
            ]
        )

        if signal_type_count >= 2:
            confidence = min(confidence + 0.1, 0.95)

        # Use max signal confidence
        all_confidences = [s.confidence for s in signals.all_signals]
        if all_confidences:
            confidence = max(confidence, max(all_confidences))

        return confidence

    def _should_require_approval(
        self,
        signals: SignalAggregation,
        confidence: float,
    ) -> bool:
        """Determine if classification requires human approval.

        Args:
            signals: Aggregated signals.
            confidence: Classification confidence.

        Returns:
            True if human approval is needed.
        """
        # Low confidence = needs approval
        if confidence < 0.7:
            return True

        # Conflicting signals = needs approval
        if signals.is_subscription and signals.requires_action:
            return True

        # New subscriptions need review anyway
        if signals.is_subscription:
            return True

        return False

    async def classify(self, message: EmailMessage) -> ClassificationResult:
        """Classify a single email message.

        Args:
            message: Email message to classify.

        Returns:
            ClassificationResult with bucket assignments and reasoning.
        """
        logger.debug(
            "Classifying message",
            message_id=message.id,
            subject=message.subject[:50] if message.subject else "(no subject)",
        )

        # Gather all signals
        signals = await self._gather_signals(message)

        # Determine storage bucket
        storage_bucket, primary_reason = self._determine_storage_bucket(signals)

        # Determine action buckets
        action_buckets, action_reasons = self._determine_action_buckets(signals)

        # Combine reason codes
        reason_codes = [primary_reason] + action_reasons

        # Calculate confidence
        confidence = self._calculate_confidence(signals, storage_bucket)

        # Determine if approval needed
        requires_approval = self._should_require_approval(signals, confidence)

        result = ClassificationResult(
            message_id=message.id,
            storage_bucket=storage_bucket,
            action_buckets=action_buckets,
            reason_codes=reason_codes,
            signals=signals.all_signals,
            confidence=confidence,
            requires_approval=requires_approval,
        )

        logger.info(
            "Classification complete",
            message_id=message.id,
            storage_bucket=storage_bucket.value,
            action_buckets=[ab.value for ab in action_buckets],
            confidence=confidence,
            requires_approval=requires_approval,
        )

        return result

    async def classify_batch(
        self,
        messages: list[EmailMessage],
    ) -> ClassificationBatch:
        """Classify a batch of email messages.

        Args:
            messages: List of email messages to classify.

        Returns:
            ClassificationBatch with all results.
        """
        from datetime import UTC, datetime

        batch = ClassificationBatch()
        batch = batch.model_copy(update={"started_at": datetime.now(UTC)})

        results: list[ClassificationResult] = []
        error_count = 0

        for message in messages:
            try:
                result = await self.classify(message)
                results.append(result)
            except Exception as e:
                logger.exception(
                    "Classification error",
                    message_id=message.id,
                    error=str(e),
                )
                error_count += 1

        return ClassificationBatch(
            results=results,
            processed_count=len(results),
            error_count=error_count,
            batch_id=batch.batch_id,
            started_at=batch.started_at,
            completed_at=datetime.now(UTC),
        )
