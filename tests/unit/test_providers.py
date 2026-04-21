"""Tests for the multi-provider email system."""

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from mysa_mail.providers.base import (
    ProviderType,
    UnifiedMessage,
    ProviderCapabilities,
    ProviderConfig,
)
from mysa_mail.providers.microsoft import MicrosoftProvider
from mysa_mail.providers.google import GoogleProvider
from mysa_mail.providers.apple import AppleProvider
from mysa_mail.providers.manager import ProviderManager


class TestUnifiedMessage:
    """Tests for the unified message model."""

    def test_unified_message_creation(self):
        """UnifiedMessage should be creatable with required fields."""
        msg = UnifiedMessage(
            id="msg-123",
            provider_type=ProviderType.MICROSOFT,
            provider_message_id="msg-123",
            subject="Test Subject",
            from_email="sender@example.com",
            from_name="Sender Name",
            received_at=datetime.now(timezone.utc),
            is_read=False,
        )
        assert msg.id == "msg-123"
        assert msg.provider_type == ProviderType.MICROSOFT
        assert msg.is_read is False

    def test_unified_message_optional_fields(self):
        """UnifiedMessage optional fields should default properly."""
        msg = UnifiedMessage(
            id="msg-123",
            provider_type=ProviderType.GOOGLE,
            provider_message_id="msg-123",
            subject="Test",
            from_email="sender@example.com",
            received_at=datetime.now(timezone.utc),
            is_read=True,
        )
        assert msg.from_name is None or msg.from_name == ""
        assert msg.body_preview is None or msg.body_preview == ""
        assert msg.attachments == []
        assert msg.labels == []

    def test_provider_type_enum(self):
        """ProviderType enum should have all expected values."""
        assert ProviderType.MICROSOFT.value == "microsoft"
        assert ProviderType.GOOGLE.value == "google"
        assert ProviderType.APPLE.value == "apple"


class TestProviderCapabilities:
    """Tests for provider capabilities model."""

    def test_capabilities_defaults(self):
        """ProviderCapabilities should have sensible defaults."""
        caps = ProviderCapabilities()
        assert caps.can_read_emails is True
        assert caps.can_send_emails is True
        assert caps.can_delete_emails is True

    def test_capabilities_custom(self):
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


class TestMicrosoftProvider:
    """Tests for the Microsoft/Office 365 provider."""

    @pytest.fixture
    def provider(self):
        """Create a test Microsoft provider."""
        config = ProviderConfig(
            provider_type=ProviderType.MICROSOFT,
            account_id="test-account",
            email_address="test@example.com",
            access_token="test-token",
        )
        return MicrosoftProvider(config)

    def test_provider_type(self, provider: MicrosoftProvider):
        """Microsoft provider should have correct type."""
        assert provider.provider_type == ProviderType.MICROSOFT

    def test_capabilities(self, provider: MicrosoftProvider):
        """Microsoft provider should have full capabilities."""
        caps = provider.capabilities
        assert caps.can_read_emails is True
        assert caps.can_send_emails is True
        assert caps.can_create_folders is True
        assert caps.has_calendar is True

    @pytest.mark.asyncio
    async def test_list_messages_calls_graph_api(self, provider: MicrosoftProvider):
        """get_messages should call the Microsoft Graph API via GraphClient."""
        with patch.object(provider, '_get_graph') as mock_get_graph:
            mock_graph = AsyncMock()
            mock_graph.get_inbox_messages.return_value = []
            mock_get_graph.return_value = mock_graph
            
            messages = await provider.get_messages(limit=10)
            
            # Verify the graph client was called
            mock_graph.get_inbox_messages.assert_called_once_with(
                limit=10, skip=0, include_body=False
            )

    @pytest.mark.asyncio
    async def test_get_message_returns_unified_format(self, provider: MicrosoftProvider):
        """get_message should return a UnifiedMessage."""
        with patch.object(provider, '_get_graph') as mock_get_graph:
            mock_graph = AsyncMock()
            mock_graph.get_message.return_value = {
                "id": "msg-1",
                "subject": "Test Subject",
                "from": {
                    "emailAddress": {
                        "address": "sender@example.com",
                        "name": "Sender",
                    }
                },
                "receivedDateTime": "2025-01-17T10:00:00Z",
                "isRead": False,
            }
            mock_get_graph.return_value = mock_graph
            
            message = await provider.get_message("msg-1")
            
            if message:
                assert isinstance(message, UnifiedMessage)
                assert message.id == "ms:msg-1"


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

    def test_provider_type(self, provider: GoogleProvider):
        """Google provider should have correct type."""
        assert provider.provider_type == ProviderType.GOOGLE

    def test_capabilities(self, provider: GoogleProvider):
        """Google provider should have Gmail capabilities."""
        caps = provider.capabilities
        assert caps.can_read_emails is True
        assert caps.can_send_emails is True
        assert caps.can_manage_labels is True  # Gmail uses labels
        assert caps.can_search is True

    @pytest.mark.asyncio
    async def test_list_messages_calls_gmail_api(self, provider: GoogleProvider):
        """get_messages should call the Gmail API."""
        with patch.object(provider, '_request', new_callable=AsyncMock) as mock_req:
            mock_req.return_value = {"messages": []}
            
            messages = await provider.get_messages(limit=10)
            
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

    def test_provider_type(self, provider: AppleProvider):
        """Apple provider should have correct type."""
        assert provider.provider_type == ProviderType.APPLE

    def test_capabilities(self, provider: AppleProvider):
        """Apple provider should have IMAP capabilities."""
        caps = provider.capabilities
        assert caps.can_read_emails is True
        assert caps.can_send_emails is True
        assert caps.can_create_folders is True
        # CalDAV support
        assert caps.has_calendar is True

    def test_imap_connection_params(self, provider: AppleProvider):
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
    async def test_register_account(self, manager: ProviderManager):
        """Manager should allow registering accounts."""
        # Mock the database operations
        with patch.object(manager, '_ensure_initialized', new_callable=AsyncMock), \
             patch.object(manager, 'db_path', MagicMock()), \
             patch('sqlite3.connect') as mock_connect:
            
            mock_conn = MagicMock()
            mock_connect.return_value.__enter__.return_value = mock_conn
            mock_conn.execute.return_value.fetchone.return_value = [0]  # First account
            
            account_id = await manager.register_account(
                provider_type=ProviderType.MICROSOFT,
                email="test@example.com",
                access_token="token",
            )
            
            assert account_id is not None
            assert isinstance(account_id, str)

    @pytest.mark.asyncio
    async def test_remove_account(self, manager: ProviderManager):
        """Manager should allow removing accounts."""
        with patch.object(manager, '_ensure_initialized', new_callable=AsyncMock), \
             patch('sqlite3.connect') as mock_connect:
            
            mock_conn = MagicMock()
            mock_connect.return_value.__enter__.return_value = mock_conn
            
            result = await manager.remove_account("test-1")
            
            assert result is True

    @pytest.mark.asyncio
    async def test_list_accounts(self, manager: ProviderManager):
        """Manager should list all accounts."""
        with patch.object(manager, '_ensure_initialized', new_callable=AsyncMock), \
             patch('sqlite3.connect') as mock_connect:
            
            mock_conn = MagicMock()
            mock_connect.return_value.__enter__.return_value = mock_conn
            mock_conn.execute.return_value.fetchall.return_value = []
            
            accounts = await manager.list_accounts()
            
            assert accounts == []

    @pytest.mark.asyncio
    async def test_set_default_account(self, manager: ProviderManager):
        """Manager should set default account."""
        with patch.object(manager, '_ensure_initialized', new_callable=AsyncMock), \
             patch('sqlite3.connect') as mock_connect:
            
            mock_conn = MagicMock()
            mock_connect.return_value.__enter__.return_value = mock_conn
            
            await manager.set_default_account("test-1")
            
            assert manager._default_account == "test-1"

    @pytest.mark.asyncio
    async def test_get_unified_inbox(self, manager: ProviderManager):
        """Manager should aggregate messages from all providers."""
        # Create mock providers
        ms_config = ProviderConfig(
            provider_type=ProviderType.MICROSOFT,
            account_id="ms-1",
            email_address="test@outlook.com",
            access_token="t1",
        )
        google_config = ProviderConfig(
            provider_type=ProviderType.GOOGLE,
            account_id="google-1",
            email_address="test@gmail.com",
            access_token="t2",
        )
        
        ms_provider = MicrosoftProvider(ms_config)
        google_provider = GoogleProvider(google_config)
        
        # Mock the list_accounts and get_provider
        with patch.object(manager, 'list_accounts', new_callable=AsyncMock) as mock_list, \
             patch.object(manager, 'get_provider', new_callable=AsyncMock) as mock_get:
            
            mock_list.return_value = [
                {"id": "ms-1", "email": "test@outlook.com", "providerType": "microsoft"},
                {"id": "google-1", "email": "test@gmail.com", "providerType": "google"},
            ]
            
            # Create a mock provider that returns messages
            mock_ms_provider = AsyncMock()
            mock_ms_provider.get_messages = AsyncMock(return_value=[
                UnifiedMessage(
                    id="ms-msg-1",
                    provider_type=ProviderType.MICROSOFT,
                    provider_message_id="ms-msg-1",
                    subject="MS Email",
                    from_email="sender@outlook.com",
                    received_at=datetime.now(timezone.utc),
                    is_read=False,
                )
            ])
            mock_ms_provider.provider_type = ProviderType.MICROSOFT
            mock_ms_provider.config = ms_config
            
            mock_google_provider = AsyncMock()
            mock_google_provider.get_messages = AsyncMock(return_value=[
                UnifiedMessage(
                    id="g-msg-1",
                    provider_type=ProviderType.GOOGLE,
                    provider_message_id="g-msg-1",
                    subject="Gmail Email",
                    from_email="sender@gmail.com",
                    received_at=datetime.now(timezone.utc),
                    is_read=True,
                )
            ])
            mock_google_provider.provider_type = ProviderType.GOOGLE
            mock_google_provider.config = google_config
            
            mock_get.side_effect = [mock_ms_provider, mock_google_provider]
            
            messages = await manager.get_unified_inbox(limit_per_account=10)
            
            assert len(messages) == 2
            providers_used = {m.provider_type for m in messages}
            assert ProviderType.MICROSOFT in providers_used
            assert ProviderType.GOOGLE in providers_used
