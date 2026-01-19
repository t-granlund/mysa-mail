"""Pytest configuration and fixtures for Mysa Mail tests.

This module provides shared fixtures for testing including mock clients,
sample data factories, and database setup.
"""

import asyncio
from collections.abc import AsyncGenerator, Generator
from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.classification import ClassificationResult, ReasonCode
from mysa_mail.models.email import EmailAddress, EmailMessage
from mysa_mail.models.rule import Rule, RuleCondition, RuleOperator
from mysa_mail.models.subscription import (
    SubscriptionCard,
    SubscriptionFrequency,
    SubscriptionStatus,
)

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tests.conftest import EmailFactory as EmailFactoryType


# =============================================================================
# Pytest Configuration
# =============================================================================


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


# =============================================================================
# Email Fixtures
# =============================================================================


@pytest.fixture
def sample_email_address() -> EmailAddress:
    """Create a sample email address."""
    return EmailAddress(
        email="sender@example.com",
        name="Test Sender",
    )


@pytest.fixture
def sample_email(sample_email_address: EmailAddress) -> EmailMessage:
    """Create a sample email message."""
    return EmailMessage(
        id=f"AAMk{uuid4().hex[:20]}",
        conversation_id=f"conv_{uuid4().hex[:10]}",
        subject="Test Email Subject",
        from_address=sample_email_address,
        to_addresses=[EmailAddress(email="recipient@example.com")],
        body_preview="This is a test email body preview.",
        received_at=datetime.now(UTC),
        is_read=False,
    )


@pytest.fixture
def urgent_email() -> EmailMessage:
    """Create an urgent email message."""
    return EmailMessage(
        id=f"AAMk{uuid4().hex[:20]}",
        subject="URGENT: Action Required",
        from_address=EmailAddress(email="boss@company.com", name="Boss"),
        body_preview="Please review and respond ASAP.",
        received_at=datetime.now(UTC),
        importance="high",
        is_read=False,
    )


@pytest.fixture
def newsletter_email() -> EmailMessage:
    """Create a newsletter email."""
    return EmailMessage(
        id=f"AAMk{uuid4().hex[:20]}",
        subject="Weekly Newsletter - Your Updates",
        from_address=EmailAddress(
            email="newsletter@substack.com",
            name="Tech Newsletter",
        ),
        body_preview="Here's your weekly roundup. To unsubscribe click here.",
        received_at=datetime.now(UTC),
        is_read=False,
    )


@pytest.fixture
def receipt_email() -> EmailMessage:
    """Create a receipt email."""
    return EmailMessage(
        id=f"AAMk{uuid4().hex[:20]}",
        subject="Your receipt from Amazon - Order #123-456",
        from_address=EmailAddress(
            email="receipts@amazon.com",
            name="Amazon.com",
        ),
        body_preview="Thank you for your purchase. Total: $49.99",
        received_at=datetime.now(UTC),
        is_read=False,
    )


@pytest.fixture
def automation_email() -> EmailMessage:
    """Create an automated notification email."""
    return EmailMessage(
        id=f"AAMk{uuid4().hex[:20]}",
        subject="[Notification] Your daily report is ready",
        from_address=EmailAddress(
            email="noreply@service.com",
            name="System Notifications",
        ),
        body_preview="This is an automated message. Do not reply.",
        received_at=datetime.now(UTC),
        is_read=False,
    )


@pytest.fixture
def business_email() -> EmailMessage:
    """Create a business domain email."""
    return EmailMessage(
        id=f"AAMk{uuid4().hex[:20]}",
        subject="Q4 Report Review",
        from_address=EmailAddress(
            email="john@httbrands.com",
            name="John Smith",
        ),
        body_preview="Please review the attached Q4 report.",
        received_at=datetime.now(UTC),
        is_read=False,
    )


# =============================================================================
# Classification Fixtures
# =============================================================================


@pytest.fixture
def sample_classification(sample_email: EmailMessage) -> ClassificationResult:
    """Create a sample classification result."""
    return ClassificationResult(
        message_id=sample_email.id,
        storage_bucket=StorageBucket.ARCHIVE,
        action_buckets=[ActionBucket.FYI],
        reason_codes=[ReasonCode.REFERENCE_SIGNAL],
        confidence=0.85,
        requires_approval=False,
    )


# =============================================================================
# Rule Fixtures
# =============================================================================


@pytest.fixture
def sample_rule() -> Rule:
    """Create a sample classification rule."""
    return Rule(
        name="HTT Brands Router",
        description="Route HTT Brands emails to business bucket",
        conditions=[
            RuleCondition(
                field="sender_domain",
                operator=RuleOperator.EQUALS,
                value="httbrands.com",
            )
        ],
        target_bucket=StorageBucket.HTT_BRANDS,
        priority=10,
        enabled=True,
    )


@pytest.fixture
def domain_rules() -> list[Rule]:
    """Create a list of domain-based rules."""
    return [
        Rule(
            name="HTT Brands",
            conditions=[
                RuleCondition(
                    field="sender_domain",
                    operator=RuleOperator.EQUALS,
                    value="httbrands.com",
                )
            ],
            target_bucket=StorageBucket.HTT_BRANDS,
            priority=10,
        ),
        Rule(
            name="Frenchies",
            conditions=[
                RuleCondition(
                    field="sender_domain",
                    operator=RuleOperator.CONTAINS,
                    value="frenchies",
                )
            ],
            target_bucket=StorageBucket.FRENCHIES,
            priority=20,
        ),
    ]


# =============================================================================
# Subscription Fixtures
# =============================================================================


@pytest.fixture
def sample_subscription() -> SubscriptionCard:
    """Create a sample subscription card."""
    return SubscriptionCard(
        sender_domain="newsletter.example.com",
        sender_email="updates@newsletter.example.com",
        display_name="Example Newsletter",
        status=SubscriptionStatus.PENDING_REVIEW,
        frequency=SubscriptionFrequency.WEEKLY,
        message_count=5,
        unread_count=2,
        engagement_score=75.0,
        sample_subjects=["Weekly Update #1", "Weekly Update #2"],
    )


# =============================================================================
# Mock Service Fixtures
# =============================================================================


@pytest.fixture
def mock_graph_client() -> MagicMock:
    """Create a mock Graph client."""
    client = MagicMock()
    client.get_inbox_messages = AsyncMock(return_value=[])
    client.get_unread_messages = AsyncMock(return_value=[])
    client.get_message = AsyncMock(return_value=None)
    client.search_messages = AsyncMock(return_value=[])
    client.mark_as_read = AsyncMock()
    client.set_categories = AsyncMock()
    client.move_message = AsyncMock(return_value="new_id")
    client.close = AsyncMock()
    return client


@pytest.fixture
def mock_auth_service() -> MagicMock:
    """Create a mock auth service."""
    auth = MagicMock()
    auth.is_authenticated.return_value = True
    auth.get_access_token = AsyncMock(return_value="mock_token")
    auth.get_accounts.return_value = [{"username": "test@example.com"}]
    return auth


# =============================================================================
# API Test Fixtures
# =============================================================================


@pytest.fixture
def test_client() -> Generator[TestClient, None, None]:
    """Create a FastAPI test client.

    Note: This fixture should be enhanced with proper dependency
    overrides for testing without actual Microsoft Graph access.
    """
    from mysa_mail.main import app

    with TestClient(app) as client:
        yield client


# =============================================================================
# Database Fixtures
# =============================================================================


@pytest.fixture
async def test_db() -> AsyncGenerator[None, None]:
    """Initialize test database.

    Creates an in-memory SQLite database for testing.
    """
    import os

    # Use in-memory database for tests
    os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

    from mysa_mail.storage.database import close_db, init_db

    await init_db()
    yield
    await close_db()


# =============================================================================
# Factory Helpers
# =============================================================================


class EmailFactory:
    """Factory for creating test emails."""

    @staticmethod
    def create(
        subject: str = "Test Subject",
        sender_email: str = "sender@example.com",
        sender_name: str | None = None,
        body_preview: str = "Test body",
        is_read: bool = False,
        importance: str = "normal",
        **kwargs: Any,
    ) -> EmailMessage:
        """Create a test email with specified attributes."""
        return EmailMessage(
            id=f"AAMk{uuid4().hex[:20]}",
            subject=subject,
            from_address=EmailAddress(email=sender_email, name=sender_name),
            body_preview=body_preview,
            received_at=datetime.now(UTC),
            is_read=is_read,
            importance=importance,
            **kwargs,
        )


@pytest.fixture
def email_factory() -> EmailFactory:
    """Get email factory fixture."""
    return EmailFactory()
