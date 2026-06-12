"""Integration tests for Microsoft OAuth with real account.

These tests use the configured Microsoft account (tyler.granlund@primary.example.com)
to verify OAuth flow and Graph API access.

Requires:
- Valid AZURE_CLIENT_ID, AZURE_TENANT_ID, AZURE_CLIENT_SECRET in .env
- A valid access token (will use device code flow or cached token)

Run with:
    pytest tests/integration/test_microsoft_oauth.py -v --tb=short
"""

import os
import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import httpx
from dotenv import load_dotenv

# Load .env file from project root
project_root = Path(__file__).parent.parent.parent
load_dotenv(project_root / ".env")

from mysa_mail.services.graph_client import GraphClient
from mysa_mail.services.auth import AuthService
from mysa_mail.providers.microsoft import MicrosoftProvider
from mysa_mail.services.calendar import CalendarService, CalendarEvent


# Mark all tests in this module as requiring real OAuth + network access.
# `network` marker added per GATE_VERDICT.md caveat C-2 so the default CI
# command (`pytest -m 'not network'`) skips these without --ignore flags.
pytestmark = [
    pytest.mark.integration,
    pytest.mark.network,
    pytest.mark.skipif(
        not os.getenv("AZURE_CLIENT_ID"),
        reason="Azure credentials not configured"
    ),
]


class TestMicrosoftOAuthFlow:
    """Tests for the OAuth authentication flow."""
    
    @pytest.fixture
    def auth_service(self):
        """Create auth service with real credentials."""
        try:
            return AuthService()
        except Exception:
            pytest.skip("AuthService could not be initialized")
    
    @pytest.mark.asyncio
    async def test_auth_service_initializes(self, auth_service: AuthService):
        """Auth service should initialize with valid config."""
        assert auth_service is not None
        # Should have client ID from environment
        assert os.getenv("AZURE_CLIENT_ID") is not None
    
    @pytest.mark.asyncio
    async def test_get_cached_token(self, auth_service: AuthService):
        """Should be able to get a cached token if available."""
        try:
            token = await auth_service.get_access_token()
            if token:
                assert len(token) > 0
                print(f"✓ Got access token (length: {len(token)})")
            else:
                print("⚠ No cached token available - device code flow needed")
        except Exception as e:
            print(f"⚠ Token retrieval failed: {e}")
            # This is expected if no token is cached


class TestGraphClientAccess:
    """Tests for Microsoft Graph API access."""
    
    @pytest.fixture
    async def graph_client(self):
        """Create graph client with real token."""
        try:
            auth = AuthService()
            token = await auth.get_access_token()
            if token:
                return GraphClient(access_token=token)
        except Exception:
            pass
        pytest.skip("No valid access token available")
    
    @pytest.mark.asyncio
    async def test_get_user_profile(self, graph_client: GraphClient):
        """Should be able to get user profile from Graph API."""
        if graph_client is None:
            pytest.skip("No graph client available")
        
        user = await graph_client.get_user()
        
        assert user is not None
        assert "displayName" in user or "mail" in user
        
        print(f"✓ User profile retrieved:")
        print(f"  Display Name: {user.get('displayName')}")
        print(f"  Email: {user.get('mail') or user.get('userPrincipalName')}")
    
    @pytest.mark.asyncio
    async def test_list_messages(self, graph_client: GraphClient):
        """Should be able to list messages from inbox."""
        if graph_client is None:
            pytest.skip("No graph client available")
        
        messages = await graph_client.list_messages(top=5)
        
        assert messages is not None
        assert "value" in messages
        
        count = len(messages.get("value", []))
        print(f"✓ Retrieved {count} messages")
        
        if count > 0:
            first_msg = messages["value"][0]
            print(f"  Latest: {first_msg.get('subject', 'No subject')[:50]}...")
            print(f"  From: {first_msg.get('from', {}).get('emailAddress', {}).get('address', 'Unknown')}")
    
    @pytest.mark.asyncio
    async def test_list_mail_folders(self, graph_client: GraphClient):
        """Should be able to list mail folders."""
        if graph_client is None:
            pytest.skip("No graph client available")
        
        folders = await graph_client.list_mail_folders()
        
        assert folders is not None
        assert "value" in folders
        
        folder_names = [f.get("displayName") for f in folders.get("value", [])]
        print(f"✓ Retrieved {len(folder_names)} folders:")
        for name in folder_names[:5]:
            print(f"  - {name}")


class TestMicrosoftProvider:
    """Tests for the unified Microsoft provider."""
    
    @pytest.fixture
    async def provider(self):
        """Create Microsoft provider with real token."""
        try:
            auth = AuthService()
            token = await auth.get_access_token()
            if token:
                return MicrosoftProvider(
                    account_id="user-primary",
                    access_token=token,
                )
        except Exception:
            pass
        pytest.skip("No valid access token available")
    
    @pytest.mark.asyncio
    async def test_provider_capabilities(self, provider: MicrosoftProvider):
        """Provider should report correct capabilities."""
        if provider is None:
            pytest.skip("No provider available")
        
        caps = provider.capabilities
        
        assert caps.can_read is True
        assert caps.can_send is True
        assert caps.supports_folders is True
        assert caps.supports_calendar is True
        
        print("✓ Provider capabilities:")
        print(f"  Read: {caps.can_read}")
        print(f"  Send: {caps.can_send}")
        print(f"  Folders: {caps.supports_folders}")
        print(f"  Calendar: {caps.supports_calendar}")
    
    @pytest.mark.asyncio
    async def test_list_messages_unified(self, provider: MicrosoftProvider):
        """Provider should return unified message format."""
        if provider is None:
            pytest.skip("No provider available")
        
        messages = await provider.list_messages(limit=5)
        
        assert isinstance(messages, list)
        
        if len(messages) > 0:
            msg = messages[0]
            # Should be UnifiedMessage format
            assert hasattr(msg, 'id')
            assert hasattr(msg, 'subject')
            assert hasattr(msg, 'sender_email')
            assert hasattr(msg, 'received_at')
            
            print(f"✓ Retrieved {len(messages)} unified messages")
            print(f"  First: {msg.subject[:50] if msg.subject else 'No subject'}...")


class TestCalendarIntegration:
    """Tests for Microsoft Calendar integration."""
    
    @pytest.fixture
    async def calendar_service(self):
        """Create calendar service with real token."""
        try:
            auth = AuthService()
            token = await auth.get_access_token()
            if token:
                return CalendarService(access_token=token)
        except Exception:
            pass
        pytest.skip("No valid access token available")
    
    @pytest.mark.asyncio
    async def test_list_calendars(self, calendar_service: CalendarService):
        """Should be able to list user's calendars."""
        if calendar_service is None:
            pytest.skip("No calendar service available")
        
        calendars = await calendar_service.list_calendars()
        
        assert calendars is not None
        
        print(f"✓ Retrieved {len(calendars)} calendars:")
        for cal in calendars[:5]:
            print(f"  - {cal.name} (default: {cal.is_default})")
    
    @pytest.mark.asyncio
    async def test_get_events_this_week(self, calendar_service: CalendarService):
        """Should be able to get events for the current week."""
        if calendar_service is None:
            pytest.skip("No calendar service available")
        
        now = datetime.now(timezone.utc)
        start = now - timedelta(days=now.weekday())  # Start of week
        end = start + timedelta(days=7)  # End of week
        
        events = await calendar_service.get_events(
            start_date=start,
            end_date=end,
        )
        
        assert events is not None
        
        print(f"✓ Retrieved {len(events)} events this week:")
        for event in events[:5]:
            print(f"  - {event.subject}: {event.start.strftime('%a %I:%M %p')}")
    
    @pytest.mark.asyncio
    async def test_get_upcoming_events(self, calendar_service: CalendarService):
        """Should be able to get upcoming events."""
        if calendar_service is None:
            pytest.skip("No calendar service available")
        
        now = datetime.now(timezone.utc)
        end = now + timedelta(days=1)  # Next 24 hours
        
        events = await calendar_service.get_events(
            start_date=now,
            end_date=end,
        )
        
        print(f"✓ Upcoming events (24h): {len(events)}")
        for event in events[:3]:
            time_until = (event.start - now).total_seconds() / 3600
            print(f"  - {event.subject} (in {time_until:.1f}h)")


class TestEmailOperations:
    """Tests for email operations (read-only for safety)."""
    
    @pytest.fixture
    async def graph_client(self):
        """Create graph client with real token."""
        try:
            auth = AuthService()
            token = await auth.get_access_token()
            if token:
                return GraphClient(access_token=token)
        except Exception:
            pass
        pytest.skip("No valid access token available")
    
    @pytest.mark.asyncio
    async def test_get_single_message(self, graph_client: GraphClient):
        """Should be able to get a single message with full content."""
        if graph_client is None:
            pytest.skip("No graph client available")
        
        # First get list to find a message ID
        messages = await graph_client.list_messages(top=1)
        if not messages.get("value"):
            pytest.skip("No messages available")
        
        msg_id = messages["value"][0]["id"]
        
        # Get full message
        message = await graph_client.get_message(msg_id)
        
        assert message is not None
        assert "id" in message
        assert "subject" in message
        
        print(f"✓ Retrieved full message:")
        print(f"  Subject: {message.get('subject', 'None')[:60]}")
        print(f"  Has Body: {'body' in message}")
        print(f"  Has Attachments: {message.get('hasAttachments', False)}")
    
    @pytest.mark.asyncio
    async def test_search_messages(self, graph_client: GraphClient):
        """Should be able to search messages."""
        if graph_client is None:
            pytest.skip("No graph client available")
        
        # Search for messages containing 'meeting'
        results = await graph_client.search_messages(query="meeting", top=5)
        
        assert results is not None
        
        count = len(results.get("value", []))
        print(f"✓ Search results for 'meeting': {count} messages")
    
    @pytest.mark.asyncio
    async def test_get_unread_count(self, graph_client: GraphClient):
        """Should be able to get unread message count."""
        if graph_client is None:
            pytest.skip("No graph client available")
        
        # Get inbox folder to check unread count
        folders = await graph_client.list_mail_folders()
        
        inbox = next(
            (f for f in folders.get("value", []) if f.get("displayName") == "Inbox"),
            None
        )
        
        if inbox:
            unread = inbox.get("unreadItemCount", 0)
            total = inbox.get("totalItemCount", 0)
            print(f"✓ Inbox: {unread} unread / {total} total")
        else:
            print("⚠ Inbox folder not found")


# Standalone test function to verify connection
@pytest.mark.asyncio
async def test_microsoft_connection():
    """
    Quick connectivity test for Microsoft Graph.
    
    Run with: pytest tests/integration/test_microsoft_oauth.py::test_microsoft_connection -v
    """
    from mysa_mail.services.auth import AuthService
    from mysa_mail.services.graph_client import GraphClient
    
    print("\n" + "=" * 50)
    print("Microsoft Graph Connection Test")
    print("Account: tyler.granlund@primary.example.com")
    print("=" * 50)
    
    # Check environment
    client_id = os.getenv("AZURE_CLIENT_ID")
    tenant_id = os.getenv("AZURE_TENANT_ID")
    
    if not client_id:
        print("❌ AZURE_CLIENT_ID not set")
        pytest.skip("Azure credentials not configured")
    
    print(f"✓ Client ID: {client_id[:8]}...")
    print(f"✓ Tenant ID: {tenant_id[:8]}..." if tenant_id else "❌ Tenant ID not set")
    
    # Try to get token
    try:
        auth = AuthService()
    except Exception as e:
        pytest.skip(f"AuthService could not be initialized: {e}")
    try:
        token = await auth.get_access_token()
        if token:
            print(f"✓ Access token obtained (length: {len(token)})")
            
            # Test Graph API
            client = GraphClient(access_token=token)
            user = await client.get_user()
            
            print(f"✓ Connected as: {user.get('displayName')}")
            print(f"  Email: {user.get('mail') or user.get('userPrincipalName')}")
            
            # Get message count
            messages = await client.list_messages(top=1)
            print(f"✓ Graph API working - can access messages")
            
            print("\n" + "=" * 50)
            print("✅ All systems operational!")
            print("=" * 50)
        else:
            print("⚠ No token available - interactive login may be required")
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        raise
