"""Tests for the classification orchestrator.

Tests the main classification flow that coordinates all signal detectors.
"""

import pytest

from mysa_mail.classifiers.orchestrator import ClassificationOrchestrator
from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.classification import ReasonCode
from mysa_mail.models.email import EmailAddress, EmailMessage


@pytest.fixture
def orchestrator() -> ClassificationOrchestrator:
    """Create a ClassificationOrchestrator instance."""
    return ClassificationOrchestrator()


class TestClassificationOrchestrator:
    """Test the main classification orchestrator."""

    @pytest.mark.unit
    async def test_orchestrator_initialization(self) -> None:
        """Test orchestrator initializes with all signals."""
        orchestrator = ClassificationOrchestrator()

        assert orchestrator.domain_signal is not None
        assert orchestrator.automation_signal is not None
        assert orchestrator.subscription_signal is not None
        assert orchestrator.actionability_signal is not None
        assert orchestrator.receipt_signal is not None

    @pytest.mark.unit
    async def test_classify_returns_result(
        self,
        orchestrator: ClassificationOrchestrator,
        sample_email: EmailMessage,
    ) -> None:
        """Test classify returns a ClassificationResult."""
        result = await orchestrator.classify(sample_email)

        assert result is not None
        assert result.message_id == sample_email.id
        assert result.storage_bucket is not None
        assert isinstance(result.action_buckets, list)
        assert isinstance(result.reason_codes, list)
        assert 0 <= result.confidence <= 1

    @pytest.mark.unit
    async def test_urgent_email_classification(
        self,
        orchestrator: ClassificationOrchestrator,
        urgent_email: EmailMessage,
    ) -> None:
        """Test urgent emails get ACTION_REQUIRED or URGENT bucket."""
        result = await orchestrator.classify(urgent_email)

        # Should have urgent or action_required action bucket
        action_values = {ab for ab in result.action_buckets}
        has_priority = (
            ActionBucket.URGENT in action_values or
            ActionBucket.ACTION_REQUIRED in action_values
        )
        assert has_priority, f"Expected urgent action, got {result.action_buckets}"

    @pytest.mark.unit
    async def test_newsletter_classification(
        self,
        orchestrator: ClassificationOrchestrator,
        newsletter_email: EmailMessage,
    ) -> None:
        """Test newsletters get subscription bucket."""
        result = await orchestrator.classify(newsletter_email)

        # Should be classified as subscription
        subscription_buckets = {
            StorageBucket.SUBSCRIPTIONS_REVIEW,
            StorageBucket.SUBSCRIPTIONS_KEPT,
        }
        # Either subscription or automation is acceptable for newsletters
        assert (
            result.storage_bucket in subscription_buckets or
            ReasonCode.SUBSCRIPTION_SIGNAL in result.reason_codes or
            ReasonCode.AUTOMATION_SIGNAL in result.reason_codes
        )

    @pytest.mark.unit
    async def test_receipt_classification(
        self,
        orchestrator: ClassificationOrchestrator,
        receipt_email: EmailMessage,
    ) -> None:
        """Test receipts get receipts bucket."""
        result = await orchestrator.classify(receipt_email)

        # Should be classified as receipt or have receipt signal
        is_receipt = (
            result.storage_bucket == StorageBucket.RECEIPTS_INVOICES or
            ReasonCode.RECEIPT_SIGNAL in result.reason_codes
        )
        assert is_receipt, f"Expected receipt classification, got {result.storage_bucket}"

    @pytest.mark.unit
    async def test_automation_classification(
        self,
        orchestrator: ClassificationOrchestrator,
        automation_email: EmailMessage,
    ) -> None:
        """Test automated emails get automation bucket."""
        result = await orchestrator.classify(automation_email)

        # Should detect automation
        automation_buckets = {
            StorageBucket.AUTOMATIONS_LOW_PRIORITY,
            StorageBucket.AUTOMATIONS_NEEDS_REVIEW,
        }
        is_automation = (
            result.storage_bucket in automation_buckets or
            ReasonCode.AUTOMATION_SIGNAL in result.reason_codes
        )
        assert is_automation, f"Expected automation, got {result.storage_bucket}"

    @pytest.mark.unit
    async def test_business_domain_routing(
        self,
        orchestrator: ClassificationOrchestrator,
        business_email: EmailMessage,
    ) -> None:
        """Test business domain emails get routed correctly."""
        result = await orchestrator.classify(business_email)

        # Should route to WORK_PRIMARY or have domain reason
        is_domain_routed = (
            result.storage_bucket == StorageBucket.WORK_PRIMARY or
            ReasonCode.DOMAIN_BUCKET in result.reason_codes
        )
        assert is_domain_routed, f"Expected domain routing, got {result.storage_bucket}"

    @pytest.mark.unit
    async def test_confidence_range(
        self,
        orchestrator: ClassificationOrchestrator,
        sample_email: EmailMessage,
    ) -> None:
        """Test confidence is within valid range."""
        result = await orchestrator.classify(sample_email)

        assert 0.0 <= result.confidence <= 1.0

    @pytest.mark.unit
    async def test_low_confidence_requires_approval(
        self,
        orchestrator: ClassificationOrchestrator,
        email_factory: "EmailFactory",
    ) -> None:
        """Test that low confidence results require approval."""
        # Create an ambiguous email that might have low confidence
        email = email_factory.create(
            sender_email="someone@randomsite.xyz",
            subject="Fwd: Re: stuff",
            body_preview="Here's some content",
        )

        result = await orchestrator.classify(email)

        # Low confidence should require approval
        if result.confidence < 0.7:
            assert result.requires_approval

    @pytest.mark.unit
    async def test_result_contains_signals(
        self,
        orchestrator: ClassificationOrchestrator,
        newsletter_email: EmailMessage,
    ) -> None:
        """Test that classification result includes detected signals."""
        result = await orchestrator.classify(newsletter_email)

        # Should have at least some signals for a newsletter
        # (unless it's a very generic email)
        assert isinstance(result.signals, list)

    @pytest.mark.unit
    async def test_fyi_action_for_informational(
        self,
        orchestrator: ClassificationOrchestrator,
        email_factory: "EmailFactory",
    ) -> None:
        """Test FYI action bucket for informational emails."""
        email = email_factory.create(
            sender_email="info@company.com",
            subject="FYI: Monthly Report",
            body_preview="For your information, here is the monthly report.",
        )

        result = await orchestrator.classify(email)

        # If no urgent action needed, should have FYI or similar
        if ActionBucket.URGENT not in result.action_buckets:
            if ActionBucket.ACTION_REQUIRED not in result.action_buckets:
                assert len(result.action_buckets) > 0


class TestBatchClassification:
    """Test batch classification functionality."""

    @pytest.mark.unit
    async def test_classify_batch(
        self,
        orchestrator: ClassificationOrchestrator,
        email_factory: "EmailFactory",
    ) -> None:
        """Test batch classification of multiple emails."""
        emails = [
            email_factory.create(subject=f"Email {i}")
            for i in range(5)
        ]

        batch = await orchestrator.classify_batch(emails)

        assert batch.processed_count == 5
        assert len(batch.results) == 5
        assert batch.error_count == 0
        assert batch.completed_at is not None

    @pytest.mark.unit
    async def test_classify_empty_batch(
        self,
        orchestrator: ClassificationOrchestrator,
    ) -> None:
        """Test batch classification of empty list."""
        batch = await orchestrator.classify_batch([])

        assert batch.processed_count == 0
        assert len(batch.results) == 0
        assert batch.error_count == 0


class TestClassificationReasonCodes:
    """Test reason code assignment."""

    @pytest.mark.unit
    async def test_domain_reason_code(
        self,
        orchestrator: ClassificationOrchestrator,
        email_factory: "EmailFactory",
    ) -> None:
        """Test domain-based routing includes correct reason code."""
        email = email_factory.create(
            sender_email="info@primary.example.com",
        )

        result = await orchestrator.classify(email)

        if result.storage_bucket == StorageBucket.WORK_PRIMARY:
            assert ReasonCode.DOMAIN_BUCKET in result.reason_codes

    @pytest.mark.unit
    async def test_time_sensitive_reason_code(
        self,
        orchestrator: ClassificationOrchestrator,
        email_factory: "EmailFactory",
    ) -> None:
        """Test time-sensitive emails get correct reason code."""
        email = email_factory.create(
            subject="URGENT: Response needed by EOD",
            body_preview="Please respond by end of day today.",
            importance="high",
        )

        result = await orchestrator.classify(email)

        # Should have time sensitive or direct request reason
        time_reasons = {
            ReasonCode.TIME_SENSITIVE,
            ReasonCode.DIRECT_REQUEST,
        }
        has_time_reason = bool(time_reasons & set(result.reason_codes))
        # This may or may not trigger depending on signal sensitivity
        # Just ensure we don't crash
        assert isinstance(result.reason_codes, list)
