"""Pytest configuration and fixtures for Mysa Mail tests.

This module provides shared fixtures for testing including mock clients,
sample data factories, dependency overrides, and database setup.

🐕 WOOF! This is the testing foundation - treat it with respect!
"""

import asyncio
from collections.abc import AsyncGenerator, Generator
from datetime import UTC, datetime, timedelta
from typing import Any, Callable
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.classification import ClassificationResult, ReasonCode
from mysa_mail.models.email import EmailAddress, EmailMessage
from mysa_mail.models.rule import Rule, RuleCondition, RuleOperator
from mysa_mail.models.subscription import (
    SubscriptionCard,
    SubscriptionFrequency,
    SubscriptionStatus,
    SubscriptionSummary,
)


# =============================================================================
# Pytest Configuration
# =============================================================================


def pytest_configure(config: pytest.Config) -> None:
    """Register custom markers."""
    config.addinivalue_line("markers", "integration: integration tests")
    config.addinivalue_line("markers", "api: API endpoint tests")
    config.addinivalue_line("markers", "unit: unit tests")
    config.addinivalue_line("markers", "slow: slow running tests")


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


# =============================================================================
# Mock Data Factories
# =============================================================================


class EmailFactory:
    """Factory for creating test emails with sensible defaults."""

    _counter = 0

    @classmethod
    def create(
        cls,
        *,
        id: str | None = None,
        subject: str = "Test Subject",
        sender_email: str = "sender@example.com",
        sender_name: str | None = "Test Sender",
        body_preview: str = "This is the body preview text.",
        body_content: str | None = None,
        body_type: str = "text",
        is_read: bool = False,
        importance: str = "normal",
        has_attachments: bool = False,
        received_at: datetime | None = None,
        conversation_id: str | None = None,
        categories: set[str] | None = None,
        web_link: str | None = None,
        to_addresses: list[EmailAddress] | None = None,
        cc_addresses: list[EmailAddress] | None = None,
        **kwargs: Any,
    ) -> EmailMessage:
        """Create a test email with specified attributes."""
        cls._counter += 1
        return EmailMessage(
            id=id or f"AAMk{uuid4().hex[:20]}",
            conversation_id=conversation_id or f"conv_{uuid4().hex[:10]}",
            subject=subject,
            from_address=EmailAddress(email=sender_email, name=sender_name),
            to_addresses=to_addresses or [EmailAddress(email="me@example.com")],
            cc_addresses=cc_addresses or [],
            body_preview=body_preview,
            body_content=body_content or body_preview,
            body_type=body_type,
            received_at=received_at or datetime.now(UTC),
            is_read=is_read,
            importance=importance,
            has_attachments=has_attachments,
            categories=categories or set(),
            web_link=web_link or f"https://outlook.live.com/mail/id/{uuid4().hex}",
            **kwargs,
        )

    @classmethod
    def create_urgent(cls, **kwargs: Any) -> EmailMessage:
        """Create an urgent email."""
        defaults = {
            "subject": "URGENT: Action Required Immediately",
            "sender_email": "boss@company.com",
            "sender_name": "The Boss",
            "body_preview": "Please respond ASAP. This is time-sensitive.",
            "importance": "high",
        }
        return cls.create(**{**defaults, **kwargs})

    @classmethod
    def create_newsletter(cls, **kwargs: Any) -> EmailMessage:
        """Create a newsletter email."""
        defaults = {
            "subject": "Weekly Tech Digest - Issue #42",
            "sender_email": "newsletter@substack.com",
            "sender_name": "Tech Weekly",
            "body_preview": "Your weekly roundup... To unsubscribe click here.",
        }
        return cls.create(**{**defaults, **kwargs})

    @classmethod
    def create_receipt(cls, **kwargs: Any) -> EmailMessage:
        """Create a receipt email."""
        defaults = {
            "subject": "Your receipt from Amazon - Order #123-456-789",
            "sender_email": "auto-confirm@amazon.com",
            "sender_name": "Amazon.com",
            "body_preview": "Thank you for your purchase! Total: $49.99",
        }
        return cls.create(**{**defaults, **kwargs})

    @classmethod
    def create_batch(cls, count: int = 5, **kwargs: Any) -> list[EmailMessage]:
        """Create a batch of emails."""
        return [
            cls.create(subject=f"Batch Email #{i+1}", **kwargs)
            for i in range(count)
        ]


class ClassificationFactory:
    """Factory for creating classification results."""

    @classmethod
    def create(
        cls,
        message_id: str | None = None,
        storage_bucket: StorageBucket = StorageBucket.ARCHIVE,
        action_buckets: list[ActionBucket] | None = None,
        reason_codes: list[ReasonCode] | None = None,
        confidence: float = 0.85,
        requires_approval: bool = False,
        **kwargs: Any,
    ) -> ClassificationResult:
        """Create a classification result."""
        return ClassificationResult(
            message_id=message_id or f"AAMk{uuid4().hex[:20]}",
            storage_bucket=storage_bucket,
            action_buckets=action_buckets or [ActionBucket.FYI],
            reason_codes=reason_codes or [ReasonCode.REFERENCE_SIGNAL],
            confidence=confidence,
            requires_approval=requires_approval,
            **kwargs,
        )

    @classmethod
    def create_urgent(cls, message_id: str | None = None) -> ClassificationResult:
        """Create urgent classification."""
        return cls.create(
            message_id=message_id,
            storage_bucket=StorageBucket.INBOX,
            action_buckets=[ActionBucket.URGENT, ActionBucket.ACTION_REQUIRED],
            reason_codes=[ReasonCode.TIME_SENSITIVE, ReasonCode.DIRECT_REQUEST],
            confidence=0.95,
        )

    @classmethod
    def create_low_confidence(cls, message_id: str | None = None) -> ClassificationResult:
        """Create low-confidence classification that needs review."""
        return cls.create(
            message_id=message_id,
            confidence=0.45,
            requires_approval=True,
        )


class RuleFactory:
    """Factory for creating rules."""

    @classmethod
    def create(
        cls,
        name: str = "Test Rule",
        description: str = "A test rule",
        field: str = "sender_domain",
        operator: RuleOperator = RuleOperator.EQUALS,
        value: str = "example.com",
        target_bucket: StorageBucket = StorageBucket.ARCHIVE,
        priority: int = 50,
        enabled: bool = True,
        **kwargs: Any,
    ) -> Rule:
        """Create a rule."""
        return Rule(
            name=name,
            description=description,
            conditions=[
                RuleCondition(field=field, operator=operator, value=value)
            ],
            target_bucket=target_bucket,
            priority=priority,
            enabled=enabled,
            **kwargs,
        )


class SubscriptionFactory:
    """Factory for creating subscription cards."""

    @classmethod
    def create(
        cls,
        sender_domain: str = "newsletter.example.com",
        sender_email: str = "updates@newsletter.example.com",
        display_name: str = "Example Newsletter",
        status: SubscriptionStatus = SubscriptionStatus.PENDING_REVIEW,
        frequency: SubscriptionFrequency = SubscriptionFrequency.WEEKLY,
        message_count: int = 10,
        unread_count: int = 3,
        engagement_score: float = 65.0,
        **kwargs: Any,
    ) -> SubscriptionCard:
        """Create a subscription card."""
        return SubscriptionCard(
            sender_domain=sender_domain,
            sender_email=sender_email,
            display_name=display_name,
            status=status,
            frequency=frequency,
            message_count=message_count,
            unread_count=unread_count,
            engagement_score=engagement_score,
            sample_subjects=["Subject 1", "Subject 2", "Subject 3"],
            **kwargs,
        )


class GroupFactory:
    """Factory for creating M365 Group mocks."""

    @classmethod
    def create(
        cls,
        id: str | None = None,
        display_name: str = "Test Group",
        mail: str | None = None,
        **kwargs: Any,
    ) -> MagicMock:
        """Create a mock M365 Group."""
        group = MagicMock()
        group.id = id or str(uuid4())
        group.display_name = display_name
        group.mail = mail or f"{display_name.lower().replace(' ', '-')}@groups.example.com"
        group.mail_nickname = display_name.lower().replace(" ", "-")
        group.description = f"Description for {display_name}"
        group.visibility = MagicMock(value="private")
        group.is_unified_group = True
        group.mail_enabled = True
        group.member_count = kwargs.get("member_count", 5)
        group.created_at = kwargs.get("created_at", datetime.now(UTC))
        return group


class ConversationFactory:
    """Factory for creating Group conversation mocks."""

    @classmethod
    def create(
        cls,
        id: str | None = None,
        topic: str = "Test Conversation",
        **kwargs: Any,
    ) -> MagicMock:
        """Create a mock conversation."""
        conv = MagicMock()
        conv.id = id or str(uuid4())
        conv.topic = topic
        conv.preview = kwargs.get("preview", "This is a preview...")
        conv.has_attachments = kwargs.get("has_attachments", False)
        conv.last_delivered_at = kwargs.get("last_delivered_at", datetime.now(UTC))
        conv.unique_senders = kwargs.get("unique_senders", ["user1@example.com"])
        conv.sender_count = len(conv.unique_senders)
        conv.age_hours = kwargs.get("age_hours", 2.5)
        return conv


# =============================================================================
# Fixture Factories (expose as fixtures)
# =============================================================================


@pytest.fixture
def email_factory() -> type[EmailFactory]:
    """Get EmailFactory class."""
    return EmailFactory


@pytest.fixture
def classification_factory() -> type[ClassificationFactory]:
    """Get ClassificationFactory class."""
    return ClassificationFactory


@pytest.fixture
def rule_factory() -> type[RuleFactory]:
    """Get RuleFactory class."""
    return RuleFactory


@pytest.fixture
def subscription_factory() -> type[SubscriptionFactory]:
    """Get SubscriptionFactory class."""
    return SubscriptionFactory


@pytest.fixture
def group_factory() -> type[GroupFactory]:
    """Get GroupFactory class."""
    return GroupFactory


# =============================================================================
# Sample Email Fixtures (for quick access)
# =============================================================================


@pytest.fixture
def sample_email() -> EmailMessage:
    """Create a sample email message."""
    return EmailFactory.create()


@pytest.fixture
def urgent_email() -> EmailMessage:
    """Create an urgent email message."""
    return EmailFactory.create_urgent()


@pytest.fixture
def newsletter_email() -> EmailMessage:
    """Create a newsletter email."""
    return EmailFactory.create_newsletter()


@pytest.fixture
def receipt_email() -> EmailMessage:
    """Create a receipt email."""
    return EmailFactory.create_receipt()


@pytest.fixture
def business_email(email_factory: type[EmailFactory]) -> EmailMessage:
    """Email from a known business domain (e.g., HTT Brands)."""
    return email_factory.create(
        sender_email="support@httbrands.com",
        sender_name="HTT Brands Support",
        subject="Your order update",
        body_preview="Your order has shipped.",
    )


@pytest.fixture
def automation_email(email_factory: type[EmailFactory]) -> EmailMessage:
    """Automated/no-reply email."""
    return email_factory.create(
        sender_email="noreply@system.com",
        sender_name=None,
        subject="System Notification",
        body_preview="This is an automated message. Do not reply.",
    )


@pytest.fixture
def sample_classification(sample_email: EmailMessage) -> ClassificationResult:
    """Create a sample classification."""
    return ClassificationFactory.create(message_id=sample_email.id)


@pytest.fixture
def sample_rule() -> Rule:
    """Create a sample rule."""
    return RuleFactory.create(target_bucket=StorageBucket.HTT_BRANDS)


@pytest.fixture
def sample_subscription() -> SubscriptionCard:
    """Create a sample subscription."""
    return SubscriptionFactory.create()


# =============================================================================
# Mock Services
# =============================================================================


@pytest.fixture
def mock_graph_client() -> MagicMock:
    """Create a comprehensive mock Graph client."""
    client = MagicMock()

    # Email operations
    client.get_inbox_messages = AsyncMock(return_value=[])
    client.get_unread_messages = AsyncMock(return_value=[])
    client.get_message = AsyncMock(return_value=None)
    client.search_messages = AsyncMock(return_value=[])
    client.mark_as_read = AsyncMock()
    client.set_categories = AsyncMock()
    client.move_message = AsyncMock(return_value="new_message_id")
    client.delete_message = AsyncMock()
    client.get_attachments = AsyncMock(return_value=[])
    client.get_thread_messages = AsyncMock(return_value=[])

    # Group operations
    client.get_my_groups = AsyncMock(return_value=[])
    client.get_group = AsyncMock(return_value=None)
    client.get_group_conversations = AsyncMock(return_value=[])
    client.get_group_threads = AsyncMock(return_value=[])
    client.search_group = AsyncMock(return_value=[])
    client.search_all = AsyncMock(return_value=MagicMock(
        query="test",
        total_results=0,
        inbox_count=0,
        group_count=0,
        inbox_results=[],
        group_results={},
        searched_groups=[],
        search_duration_ms=50.0,
    ))

    # Lifecycle
    client.close = AsyncMock()
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=None)

    return client


@pytest.fixture
def mock_orchestrator() -> MagicMock:
    """Create a mock classification orchestrator."""
    orchestrator = MagicMock()
    orchestrator.classify = AsyncMock(
        return_value=ClassificationFactory.create()
    )
    orchestrator.classify_batch = AsyncMock(
        return_value=MagicMock(
            processed_count=0,
            results=[],
            error_count=0,
            completed_at=datetime.now(UTC),
        )
    )
    return orchestrator


@pytest.fixture
def mock_rule_engine() -> MagicMock:
    """Create a mock rule engine."""
    engine = MagicMock()
    engine.rule_set = MagicMock()
    engine.rule_set.rules = []
    engine.rule_set.enabled_rules = []
    engine.rule_set.get_rule_by_id = MagicMock(return_value=None)
    engine.rule_set.get_stats = MagicMock(return_value={
        "total_rules": 0,
        "enabled_rules": 0,
        "total_matches": 0,
    })
    engine.add_rule = MagicMock()
    engine.remove_rule = MagicMock(return_value=True)
    return engine


@pytest.fixture
def mock_subscription_manager() -> MagicMock:
    """Create a mock subscription manager."""
    manager = MagicMock()
    manager.get_all_cards = AsyncMock(return_value=[])
    manager.get_pending_review = AsyncMock(return_value=[])
    manager.get_card = AsyncMock(return_value=None)
    manager.keep_subscription = AsyncMock()
    manager.unsubscribe = AsyncMock()
    manager.block_sender = AsyncMock()
    manager.get_summary = AsyncMock(return_value=SubscriptionSummary(
        total_subscriptions=0,
        kept_count=0,
        pending_count=0,
        unsubscribed_count=0,
        blocked_count=0,
        total_messages=0,
        avg_engagement=0.0,
    ))
    return manager


@pytest.fixture
def mock_approval_workflow() -> MagicMock:
    """Create a mock approval workflow."""
    workflow = MagicMock()
    workflow.create_approval = AsyncMock()
    workflow.get_pending = AsyncMock(return_value=[])
    workflow.approve = AsyncMock()
    workflow.reject = AsyncMock()
    return workflow


@pytest.fixture
def mock_auth_service() -> MagicMock:
    """Create a mock auth service."""
    auth = MagicMock()
    auth.is_authenticated.return_value = True
    auth.get_access_token = AsyncMock(return_value="mock_access_token_12345")
    auth.get_accounts.return_value = [{"username": "test@example.com"}]
    return auth


# =============================================================================
# Test Client with Dependency Overrides
# =============================================================================


@pytest.fixture
def app_with_mocks(
    mock_graph_client: MagicMock,
    mock_orchestrator: MagicMock,
    mock_rule_engine: MagicMock,
    mock_subscription_manager: MagicMock,
    mock_approval_workflow: MagicMock,
) -> FastAPI:
    """Create FastAPI app with all dependencies mocked."""
    from mysa_mail.main import app
    from mysa_mail.api import deps

    # Override dependencies
    async def override_graph():
        yield mock_graph_client

    async def override_orchestrator():
        return mock_orchestrator

    async def override_rule_engine():
        return mock_rule_engine

    async def override_subscription_manager():
        return mock_subscription_manager

    async def override_approval_workflow():
        return mock_approval_workflow

    app.dependency_overrides[deps.get_graph_client_from_token] = override_graph
    app.dependency_overrides[deps.get_orchestrator_dep] = override_orchestrator
    app.dependency_overrides[deps.get_rule_engine_dep] = override_rule_engine
    app.dependency_overrides[deps.get_subscription_manager_dep] = override_subscription_manager
    app.dependency_overrides[deps.get_approval_workflow_dep] = override_approval_workflow

    yield app

    # Cleanup
    app.dependency_overrides.clear()


@pytest.fixture
def authenticated_client(app_with_mocks: FastAPI) -> Generator[TestClient, None, None]:
    """Create a test client with mocked authentication."""
    with TestClient(app_with_mocks) as client:
        # Add auth header to all requests
        client.headers["Authorization"] = "Bearer mock_test_token_xyz"
        yield client


@pytest.fixture
def unauthenticated_client() -> Generator[TestClient, None, None]:
    """Create a test client without authentication."""
    from mysa_mail.main import app
    with TestClient(app) as client:
        yield client


@pytest.fixture
def test_client() -> Generator[TestClient, None, None]:
    """Alias for unauthenticated_client - basic test client without auth.
    
    This is the standard fixture name used by many test files.
    """
    from mysa_mail.main import app
    with TestClient(app) as client:
        yield client


@pytest.fixture
async def async_client(app_with_mocks: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    """Create an async test client for concurrent testing."""
    async with AsyncClient(
        transport=ASGITransport(app=app_with_mocks),
        base_url="http://test",
        headers={"Authorization": "Bearer mock_test_token_xyz"},
    ) as client:
        yield client


# =============================================================================
# Database Fixtures
# =============================================================================


@pytest.fixture
async def test_db() -> AsyncGenerator[None, None]:
    """Initialize test database with in-memory SQLite."""
    import os
    os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

    from mysa_mail.storage.database import close_db, init_db
    await init_db()
    yield
    await close_db()


# =============================================================================
# Utility Fixtures
# =============================================================================


@pytest.fixture
def valid_message_id() -> str:
    """Generate a valid-looking message ID."""
    return f"AAMkAGI2TG93bWF_{uuid4().hex[:30]}"


@pytest.fixture
def valid_uuid() -> str:
    """Generate a valid UUID string."""
    return str(uuid4())


@pytest.fixture
def sample_bearer_token() -> str:
    """Generate a sample bearer token."""
    return "eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.mock_token_payload.signature"
