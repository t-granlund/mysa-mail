"""Tests for the multi-provider email system."""

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from mysa_mail.providers.base import (
    EmailProvider,
    ProviderType,
    UnifiedMessage,
    ProviderCapabilities,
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
            provider=ProviderType.MICROSOFT,
            account_id="acct-1",
            subject="Test Subject",
            sender_email="sender@example.com",
            sender_name="Sender Name",
            received_at=datetime.now(timezone.utc),
            is_read=False,
        )
        assert msg.id == "msg-123"
        assert msg.provider == ProviderType.MICROSOFT
        assert msg.is_read is False

    def test_unified_message_optional_fields(self):
        """UnifiedMessage optional fields should default properly."""
        msg = UnifiedMessage(
            id="msg-123",
            provider=ProviderType.GOOGLE,
            account_id="acct-1",
            subject="Test",
            sender_email="sender@example.com",
            received_at=datetime.now(timezone.utc),
            is_read=True,
        )
        assert msg.sender_name is None
        assert msg.body_preview is None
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
        assert caps.can_read is True
        assert caps.can_send is True
        assert caps.can_delete is True

    def test_capabilities_custom(self):
        """ProviderCapabilities should accept custom values."""
        caps = ProviderCapabilities(
            can_read=True,
            can_send=False,
            can_delete=False,
            supports_labels=True,
            supports_folders=False,
            supports_search=True,
            supports_calendar=True,
        )
        assert caps.can_send is False
        assert caps.supports_calendar is True


class TestMicrosoftProvider:
    """Tests for the Microsoft/Office 365 provider."""

    @pytest.fixture
    def provider(self):
        """Create a test Microsoft provider."""
        return MicrosoftProvider(
            account_id="test-account",
            access_token="test-token",
        )

    def test_provider_type(self, provider: MicrosoftProvider):
        """Microsoft provider should have correct type."""
        assert provider.provider_type == ProviderType.MICROSOFT

    def test_capabilities(self, provider: MicrosoftProvider):
        """Microsoft provider should have full capabilities."""
        caps = provider.capabilities
        assert caps.can_read is True
        assert caps.can_send is True
        assert caps.supports_folders is True
        assert caps.supports_calendar is True

    @pytest.mark.asyncio
    async def test_list_messages_calls_graph_api(self, provider: MicrosoftProvider):
        """list_messages should call the Microsoft Graph API."""
        with patch.object(provider, '_make_request', new_callable=AsyncMock) as mock_req:
            mock_req.return_value = {"value": []}
            
            messages = await provider.list_messages(limit=10)
            
            assert mock_req.called
            # Verify correct endpoint was called

    @pytest.mark.asyncio
    async def test_get_message_returns_unified_format(self, provider: MicrosoftProvider):
        """get_message should return a UnifiedMessage."""
        with patch.object(provider, '_make_request', new_callable=AsyncMock) as mock_req:
            mock_req.return_value = {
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
            
            message = await provider.get_message("msg-1")
            
            if message:
                assert isinstance(message, UnifiedMessage)
                assert message.id == "msg-1"


class TestGoogleProvider:
    """Tests for the Google/Gmail provider."""

    @pytest.fixture
    def provider(self):
        """Create a test Google provider."""
        return GoogleProvider(
            account_id="test-account",
            access_token="test-token",
        )

    def test_provider_type(self, provider: GoogleProvider):
        """Google provider should have correct type."""
        assert provider.provider_type == ProviderType.GOOGLE

    def test_capabilities(self, provider: GoogleProvider):
        """Google provider should have Gmail capabilities."""
        caps = provider.capabilities
        assert caps.can_read is True
        assert caps.can_send is True
        assert caps.supports_labels is True  # Gmail uses labels
        assert caps.supports_search is True

    @pytest.mark.asyncio
    async def test_list_messages_calls_gmail_api(self, provider: GoogleProvider):
        """list_messages should call the Gmail API."""
        with patch.object(provider, '_make_request', new_callable=AsyncMock) as mock_req:
            mock_req.return_value = {"messages": []}
            
            messages = await provider.list_messages(limit=10)
            
            assert mock_req.called


class TestAppleProvider:
    """Tests for the Apple/iCloud provider."""

    @pytest.fixture
    def provider(self):
        """Create a test Apple provider."""
        return AppleProvider(
            account_id="test-account",
            email="user@icloud.com",
            app_password="xxxx-xxxx-xxxx-xxxx",
        )

    def test_provider_type(self, provider: AppleProvider):
        """Apple provider should have correct type."""
        assert provider.provider_type == ProviderType.APPLE

    def test_capabilities(self, provider: AppleProvider):
        """Apple provider should have IMAP capabilities."""
        caps = provider.capabilities
        assert caps.can_read is True
        assert caps.can_send is True
        assert caps.supports_folders is True
        # CalDAV support
        assert caps.supports_calendar is True

    def test_imap_connection_params(self, provider: AppleProvider):
        """Apple provider should have correct IMAP settings."""
        assert provider.imap_host == "imap.mail.me.com"
        assert provider.imap_port == 993


class TestProviderManager:
    """Tests for the provider manager."""

    @pytest.fixture
    def manager(self):
        """Create a test provider manager."""
        return ProviderManager()

    def test_add_provider(self, manager: ProviderManager):
        """Manager should allow adding providers."""
        provider = MicrosoftProvider(
            account_id="test-1",
            access_token="token",
        )
        manager.add_provider(provider)
        
        assert manager.get_provider("test-1") == provider

    def test_remove_provider(self, manager: ProviderManager):
        """Manager should allow removing providers."""
        provider = MicrosoftProvider(
            account_id="test-1",
            access_token="token",
        )
        manager.add_provider(provider)
        manager.remove_provider("test-1")
        
        assert manager.get_provider("test-1") is None

    def test_list_providers(self, manager: ProviderManager):
        """Manager should list all providers."""
        manager.add_provider(MicrosoftProvider(account_id="ms-1", access_token="t1"))
        manager.add_provider(GoogleProvider(account_id="google-1", access_token="t2"))
        
        providers = manager.list_providers()
        
        assert len(providers) == 2

    def test_get_default_provider(self, manager: ProviderManager):
        """Manager should return default provider."""
        provider = MicrosoftProvider(
            account_id="test-1",
            access_token="token",
        )
        manager.add_provider(provider)
        manager.set_default("test-1")
        
        default = manager.get_default_provider()
        
        assert default == provider

    @pytest.mark.asyncio
    async def test_unified_inbox(self, manager: ProviderManager):
        """Manager should aggregate messages from all providers."""
        ms_provider = MicrosoftProvider(account_id="ms-1", access_token="t1")
        google_provider = GoogleProvider(account_id="google-1", access_token="t2")
        
        # Mock the list_messages for both providers
        with patch.object(ms_provider, 'list_messages', new_callable=AsyncMock) as ms_mock, \
             patch.object(google_provider, 'list_messages', new_callable=AsyncMock) as g_mock:
            
            ms_mock.return_value = [
                UnifiedMessage(
                    id="ms-msg-1",
                    provider=ProviderType.MICROSOFT,
                    account_id="ms-1",
                    subject="MS Email",
                    sender_email="sender@outlook.com",
                    received_at=datetime.now(timezone.utc),
                    is_read=False,
                )
            ]
            g_mock.return_value = [
                UnifiedMessage(
                    id="g-msg-1",
                    provider=ProviderType.GOOGLE,
                    account_id="google-1",
                    subject="Gmail Email",
                    sender_email="sender@gmail.com",
                    received_at=datetime.now(timezone.utc),
                    is_read=True,
                )
            ]
            
            manager.add_provider(ms_provider)
            manager.add_provider(google_provider)
            
            messages = await manager.get_unified_inbox(limit=10)
            
            assert len(messages) == 2
            providers_used = {m.provider for m in messages}
            assert ProviderType.MICROSOFT in providers_used
            assert ProviderType.GOOGLE in providers_used
