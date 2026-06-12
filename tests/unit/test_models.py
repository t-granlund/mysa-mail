"""Unit tests for domain models."""

import pytest

from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.email import EmailAddress, EmailMessage
from mysa_mail.models.rule import Rule, RuleCondition, RuleOperator
from mysa_mail.models.subscription import SubscriptionCard, SubscriptionStatus


class TestEmailAddress:
    """Tests for EmailAddress model."""

    def test_domain_extraction(self):
        """Test domain is correctly extracted."""
        addr = EmailAddress(email="test@example.com", name="Test")
        assert addr.domain == "example.com"

    def test_email_normalization(self):
        """Test email is normalized to lowercase."""
        addr = EmailAddress(email="TEST@EXAMPLE.COM")
        assert addr.email == "test@example.com"

    def test_display_with_name(self):
        """Test display format with name."""
        addr = EmailAddress(email="test@example.com", name="Test User")
        assert addr.display == "Test User <test@example.com>"

    def test_display_without_name(self):
        """Test display format without name."""
        addr = EmailAddress(email="test@example.com")
        assert addr.display == "test@example.com"


class TestEmailMessage:
    """Tests for EmailMessage model."""

    def test_sender_domain(self, sample_email: EmailMessage):
        """Test sender domain property."""
        assert sample_email.sender_domain == "example.com"

    def test_is_urgent(self, urgent_email: EmailMessage):
        """Test urgency detection from importance flag."""
        assert urgent_email.is_urgent is True

    def test_not_urgent_normal_importance(self, sample_email: EmailMessage):
        """Test normal importance is not urgent."""
        assert sample_email.is_urgent is False


class TestActionBucket:
    """Tests for ActionBucket enum."""

    def test_display_name(self):
        """Test display name formatting."""
        assert ActionBucket.ACTION_REQUIRED.display_name == "Action Required"
        assert ActionBucket.FYI.display_name == "Fyi"

    def test_emoji(self):
        """Test emoji mapping."""
        assert ActionBucket.URGENT.emoji == "🔥"
        assert ActionBucket.ACTION_REQUIRED.emoji == "🎯"

    def test_priority_ordering(self):
        """Test priority values for sorting."""
        assert ActionBucket.URGENT.priority < ActionBucket.ACTION_REQUIRED.priority
        assert ActionBucket.ACTION_REQUIRED.priority < ActionBucket.FYI.priority


class TestStorageBucket:
    """Tests for StorageBucket enum."""

    def test_business_bucket_detection(self):
        """Test business bucket property."""
        assert StorageBucket.WORK_PRIMARY.is_business_bucket is True
        assert StorageBucket.WORK_BRAND_A.is_business_bucket is True
        assert StorageBucket.ARCHIVE.is_business_bucket is False

    def test_subscription_bucket_detection(self):
        """Test subscription bucket property."""
        assert StorageBucket.SUBSCRIPTIONS_REVIEW.is_subscription_bucket is True
        assert StorageBucket.SUBSCRIPTIONS_KEPT.is_subscription_bucket is True
        assert StorageBucket.ARCHIVE.is_subscription_bucket is False

    def test_get_business_buckets(self):
        """Test getting all business buckets."""
        business = StorageBucket.get_business_buckets()
        assert StorageBucket.WORK_PRIMARY in business
        assert StorageBucket.ARCHIVE not in business


class TestRuleCondition:
    """Tests for RuleCondition model."""

    def test_valid_field(self):
        """Test valid field names."""
        cond = RuleCondition(
            field="sender_domain",
            operator=RuleOperator.EQUALS,
            value="example.com",
        )
        assert cond.field == "sender_domain"

    def test_invalid_field_raises(self):
        """Test invalid field name raises error."""
        with pytest.raises(ValueError):
            RuleCondition(
                field="invalid_field",
                operator=RuleOperator.EQUALS,
                value="test",
            )

    def test_display_format(self):
        """Test condition display string."""
        cond = RuleCondition(
            field="sender_domain",
            operator=RuleOperator.EQUALS,
            value="example.com",
        )
        display = cond.to_display()
        assert "sender_domain" in display
        assert "example.com" in display


class TestRule:
    """Tests for Rule model."""

    def test_effective_storage_bucket(self, sample_rule: Rule):
        """Test effective storage bucket resolution."""
        assert sample_rule.effective_storage_bucket == StorageBucket.WORK_PRIMARY

    def test_display_format(self, sample_rule: Rule):
        """Test rule display string."""
        display = sample_rule.to_display()
        assert sample_rule.name in display
        assert "Work Primary" in display


class TestSubscriptionCard:
    """Tests for SubscriptionCard model."""

    def test_read_rate_calculation(self, sample_subscription: SubscriptionCard):
        """Test read rate percentage."""
        # 10 messages, 3 unread = 7 read = 70%
        assert sample_subscription.read_rate == 70.0

    def test_effective_display_name(self, sample_subscription: SubscriptionCard):
        """Test display name with fallback."""
        assert sample_subscription.effective_display_name == "Example Newsletter"

    def test_effective_display_name_fallback(self):
        """Test display name falls back to domain."""
        card = SubscriptionCard(
            sender_domain="test.com",
            sender_email="news@test.com",
            display_name="",
        )
        assert card.effective_display_name == "test.com"

    def test_with_updated_status(self, sample_subscription: SubscriptionCard):
        """Test status update creates new card."""
        updated = sample_subscription.with_updated_status(SubscriptionStatus.KEPT)
        assert updated.status == SubscriptionStatus.KEPT
        assert sample_subscription.status == SubscriptionStatus.PENDING_REVIEW  # Original unchanged

    def test_with_new_message(self, sample_subscription: SubscriptionCard):
        """Test adding new message updates counts."""
        updated = sample_subscription.with_new_message("New Subject")
        assert updated.message_count == 11  # 10 + 1
        assert updated.unread_count == 4  # 3 + 1 (new messages are unread)
        assert "New Subject" in updated.sample_subjects
