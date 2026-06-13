"""Tests for the multi-provider email system."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from mysa_mail.providers.apple import AppleProvider
from mysa_mail.providers.base import (
    ProviderCapabilities,
    ProviderConfig,
    ProviderType,
    UnifiedMessage,
)
from mysa_mail.providers.google import GoogleProvider
from mysa_mail.providers.manager import ProviderManager


class TestUnifiedMessage:
    """Tests for the unified message model."""

    def test_unified_message_creation(self) -> None:
        """UnifiedMessage should be creatable with required fields."""
        msg = UnifiedMessage(
            id="msg-123",
            provider_type=ProviderType.GOOGLE,
            provider_message_id="msg-123",
            subject="Test Subject",
            from_email="sender@example.com",
            from_name="Sender Name",
            received_at=datetime.now(UTC),
            is_read=False,
        )
        assert msg.id == "msg-123"
        assert msg.provider_type == ProviderType.GOOGLE
        assert msg.is_read is False

    def test_unified_message_optional_fields(self) -> None:
        """UnifiedMessage optional fields should default properly."""
        msg = UnifiedMessage(
            id="msg-123",
            provider_type=ProviderType.APPLE,
            provider_message_id="msg-123",
            subject="Test",
            from_email="sender@example.com",
            received_at=datetime.now(UTC),
            is_read=True,
        )
        assert msg.from_name is None or msg.from_name == ""
        assert msg.body_preview is None or msg.body_preview == ""
        assert msg.attachments == []
        assert msg.labels == []

    def test_provider_type_enum(self) -> None:
        """ProviderType enum should have expected values."""
        assert ProviderType.GOOGLE.value == "google"
        assert ProviderType.APPLE.value == "apple"


class TestProviderCapabilities:
    """Tests for provider capabilities model."""

    def test_capabilities_defaults(self) -> None:
        """ProviderCapabilities should have sensible defaults."""
        caps = ProviderCapabilities()
        assert caps.can_read_emails is True
        assert caps.can_send_emails is True
        assert caps.can_delete_emails is True

    def test_capabilities_custom(self) -> None:
        """ProviderCapabilities should accept custom values."""
        caps = ProviderCapabilities(
            can_read_emails=True,
            can_send_emails=False,
            can_delete_emails=False,
            can_manage_labels=True,
            can_create_folders=False,
            can_search=True,
            has_calendar=True,
        )
        assert caps.can_send_emails is False
        assert caps.has_calendar is True


class TestGoogleProvider:
    """Tests for the Google/Gmail provider."""

    @pytest.fixture
    def provider(self):
        """Create a test Google provider."""
        config = ProviderConfig(
            provider_type=ProviderType.GOOGLE,
            account_id="test-account",
            email_address="test@gmail.com",
            access_token="test-token",
        )
        return GoogleProvider(config)

    def test_provider_type(self, provider: GoogleProvider) -> None:
        """Google provider should have correct type."""
        assert provider.provider_type == ProviderType.GOOGLE

    def test_capabilities(self, provider: GoogleProvider) -> None:
        """Google provider should have Gmail capabilities."""
        caps = provider.capabilities
        assert caps.can_read_emails is True
        assert caps.can_send_emails is True
        assert caps.can_manage_labels is True  # Gmail uses labels
        assert caps.can_search is True

    @pytest.mark.asyncio
    async def test_list_messages_calls_gmail_api(self, provider: GoogleProvider) -> None:
        """get_messages should call the Gmail API."""
        with patch.object(provider, '_request', new_callable=AsyncMock) as mock_req:
            mock_req.return_value = {"messages": []}

            await provider.get_messages(limit=10)

            assert mock_req.called


class TestAppleProvider:
    """Tests for the Apple/iCloud provider."""

    @pytest.fixture
    def provider(self):
        """Create a test Apple provider."""
        config = ProviderConfig(
            provider_type=ProviderType.APPLE,
            account_id="test-account",
            email_address="user@icloud.com",
            password="xxxx-xxxx-xxxx-xxxx",
        )
        return AppleProvider(config)

    def test_provider_type(self, provider: AppleProvider) -> None:
        """Apple provider should have correct type."""
        assert provider.provider_type == ProviderType.APPLE

    def test_capabilities(self, provider: AppleProvider) -> None:
        """Apple provider should have IMAP capabilities."""
        caps = provider.capabilities
        assert caps.can_read_emails is True
        assert caps.can_send_emails is True
        assert caps.can_create_folders is True
        # CalDAV support
        assert caps.has_calendar is True

    def test_imap_connection_params(self, provider: AppleProvider) -> None:
        """Apple provider should have correct IMAP settings."""
        assert provider.config.imap_host == "imap.mail.me.com"
        assert provider.config.imap_port == 993


class TestProviderManager:
    """Tests for the provider manager."""

    @pytest.fixture
    async def manager(self):
        """Create a test provider manager."""
        manager = ProviderManager()
        # Mock the database initialization
        manager._initialized = True
        return manager

    @pytest.mark.asyncio
    async def test_register_account(self, manager: ProviderManager) -> None:
        """Manager should allow registering accounts."""
        # Mock the database operations
        with patch.object(manager, '_ensure_initialized', new_callable=AsyncMock), \
             patch.object(manager, 'db_path', MagicMock()), \
             patch('sqlite3.connect') as mock_connect:

            mock_conn = MagicMock()
            mock_connect.return_value.__enter__.return_value = mock_conn
            mock_conn.execute.return_value.fetchone.return_value = [0]  # First account

            account_id = await manager.register_account(
                provider_type=ProviderType.GOOGLE,
                email="test@gmail.com",
                access_token="token",
            )

            assert account_id is not None
            assert isinstance(account_id, str)

    @pytest.mark.asyncio
    async def test_remove_account(self, manager: ProviderManager) -> None:
        """Manager should allow removing accounts."""
        with patch.object(manager, '_ensure_initialized', new_callable=AsyncMock), \
             patch.object(manager, 'db_path', MagicMock()), \
             patch('sqlite3.connect') as mock_connect:

            mock_conn = MagicMock()
            mock_connect.return_value.__enter__.return_value = mock_conn

            await manager.remove_account("test-id")

            assert mock_conn.execute.called

    @pytest.mark.asyncio
    async def test_list_accounts(self, manager: ProviderManager) -> None:
        """Manager should list registered accounts."""
        with patch.object(manager, '_ensure_initialized', new_callable=AsyncMock), \
             patch.object(manager, 'db_path', MagicMock()), \
             patch('sqlite3.connect') as mock_connect:

            mock_conn = MagicMock()
            mock_connect.return_value.__enter__.return_value = mock_conn
            mock_conn.execute.return_value = [
                {"id": "1", "email": "a@gmail.com", "display_name": "A", "provider_type": "google", "is_default": 1},
                {"id": "2", "email": "b@icloud.com", "display_name": "B", "provider_type": "apple", "is_default": 0},
            ]

            accounts = await manager.list_accounts()
            assert len(accounts) == 2
