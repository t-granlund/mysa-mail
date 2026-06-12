"""Unit tests for classification system."""

import pytest

from mysa_mail.classifiers.orchestrator import ClassificationOrchestrator
from mysa_mail.classifiers.signals.actionability import ActionabilitySignal
from mysa_mail.classifiers.signals.automation import AutomationSignal
from mysa_mail.classifiers.signals.domain import DomainSignal
from mysa_mail.classifiers.signals.receipt import ReceiptSignal
from mysa_mail.classifiers.signals.subscription import SubscriptionSignal
from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.email import EmailMessage


class TestDomainSignal:
    """Tests for domain-based routing signal."""

    @pytest.fixture
    def signal(self) -> DomainSignal:
        return DomainSignal()

    @pytest.mark.asyncio
    async def test_matches_exact_domain(self, signal: DomainSignal, business_email: EmailMessage):
        """Test exact domain matching."""
        matches = await signal.detect(business_email)
        assert len(matches) > 0
        assert matches[0].metadata["bucket"] == StorageBucket.WORK_PRIMARY.value

    @pytest.mark.asyncio
    async def test_no_match_unknown_domain(self, signal: DomainSignal, sample_email: EmailMessage):
        """Test no match for unknown domain."""
        matches = await signal.detect(sample_email)
        assert len(matches) == 0


class TestAutomationSignal:
    """Tests for automation signal detection."""

    @pytest.fixture
    def signal(self) -> AutomationSignal:
        return AutomationSignal()

    @pytest.mark.asyncio
    async def test_detects_noreply(self, signal: AutomationSignal, automation_email: EmailMessage):
        """Test detection of no-reply sender."""
        matches = await signal.detect(automation_email)
        assert len(matches) > 0
        assert any(m.metadata["category"] == "no-reply" for m in matches)

    @pytest.mark.asyncio
    async def test_detects_automated_message(self, signal: AutomationSignal, automation_email: EmailMessage):
        """Test detection of automated message indicators."""
        matches = await signal.detect(automation_email)
        assert len(matches) > 0


class TestSubscriptionSignal:
    """Tests for subscription signal detection."""

    @pytest.fixture
    def signal(self) -> SubscriptionSignal:
        return SubscriptionSignal()

    @pytest.mark.asyncio
    async def test_detects_newsletter(self, signal: SubscriptionSignal, newsletter_email: EmailMessage):
        """Test detection of newsletter."""
        matches = await signal.detect(newsletter_email)
        assert len(matches) > 0

    @pytest.mark.asyncio
    async def test_detects_known_platform(self, signal: SubscriptionSignal, newsletter_email: EmailMessage):
        """Test detection via known newsletter platform."""
        matches = await signal.detect(newsletter_email)
        # substack.com is in known platforms
        assert any(m.metadata.get("category") == "newsletter_platform" for m in matches)


class TestReceiptSignal:
    """Tests for receipt signal detection."""

    @pytest.fixture
    def signal(self) -> ReceiptSignal:
        return ReceiptSignal()

    @pytest.mark.asyncio
    async def test_detects_receipt(self, signal: ReceiptSignal, receipt_email: EmailMessage):
        """Test detection of receipt email."""
        matches = await signal.detect(receipt_email)
        assert len(matches) > 0


class TestActionabilitySignal:
    """Tests for actionability signal detection."""

    @pytest.fixture
    def signal(self) -> ActionabilitySignal:
        return ActionabilitySignal()

    @pytest.mark.asyncio
    async def test_detects_urgent(self, signal: ActionabilitySignal, urgent_email: EmailMessage):
        """Test detection of urgent email."""
        matches = await signal.detect(urgent_email)
        assert len(matches) > 0
        assert any(m.metadata.get("action_type") == "time_sensitive" for m in matches)


class TestClassificationOrchestrator:
    """Tests for the classification orchestrator."""

    @pytest.fixture
    def orchestrator(self) -> ClassificationOrchestrator:
        return ClassificationOrchestrator()

    @pytest.mark.asyncio
    async def test_classifies_business_email(self, orchestrator: ClassificationOrchestrator, business_email: EmailMessage):
        """Test classification of business domain email."""
        result = await orchestrator.classify(business_email)
        assert result.storage_bucket == StorageBucket.WORK_PRIMARY
        assert result.confidence >= 0.8

    @pytest.mark.asyncio
    async def test_classifies_newsletter(self, orchestrator: ClassificationOrchestrator, newsletter_email: EmailMessage):
        """Test classification of newsletter email."""
        result = await orchestrator.classify(newsletter_email)
        assert result.storage_bucket == StorageBucket.SUBSCRIPTIONS_REVIEW

    @pytest.mark.asyncio
    async def test_classifies_receipt(self, orchestrator: ClassificationOrchestrator, receipt_email: EmailMessage):
        """Test classification of receipt email."""
        result = await orchestrator.classify(receipt_email)
        assert result.storage_bucket == StorageBucket.RECEIPTS_INVOICES

    @pytest.mark.asyncio
    async def test_classifies_urgent_with_action_bucket(self, orchestrator: ClassificationOrchestrator, urgent_email: EmailMessage):
        """Test classification includes urgent action bucket."""
        result = await orchestrator.classify(urgent_email)
        assert ActionBucket.URGENT in result.action_buckets or ActionBucket.ACTION_REQUIRED in result.action_buckets
