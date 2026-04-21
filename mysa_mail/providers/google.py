"""Google Gmail Provider.

Provides access to consumer Gmail accounts via the Gmail API.
Supports OAuth2 authentication flow.

Required OAuth Scopes:
- https://www.googleapis.com/auth/gmail.readonly
- https://www.googleapis.com/auth/gmail.modify
- https://www.googleapis.com/auth/gmail.send (optional)
"""

import base64
import json
from datetime import datetime, UTC
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Any

import httpx

from mysa_mail.providers.base import (
    BaseProvider,
    ProviderType,
    ProviderConfig,
    ProviderCapabilities,
    UnifiedMessage,
    UnifiedFolder,
)
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

# Google API endpoints
GMAIL_API_BASE = "https://gmail.googleapis.com/gmail/v1"
GOOGLE_OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"


class GoogleProvider(BaseProvider):
    """
    Google Gmail provider for consumer accounts.
    
    Uses Gmail API with OAuth2 authentication.
    """
    
    def __init__(
        self,
        config: ProviderConfig,
        client_id: str | None = None,
        client_secret: str | None = None,
    ):
        super().__init__(config)
        
        self.client_id = client_id
        self.client_secret = client_secret
        
        # Gmail capabilities
        self._capabilities = ProviderCapabilities(
            can_read_emails=True,
            can_send_emails=True,
            can_create_drafts=True,
            can_delete_emails=True,
            can_move_emails=True,  # Via labels
            can_search=True,
            can_create_folders=True,  # Labels
            can_manage_labels=True,
            has_calendar=False,  # Separate Google Calendar API
            can_read_calendar=False,
            can_write_calendar=False,
            supports_push_notifications=True,  # Watch API
            supports_delta_sync=True,  # history.list
            supports_batch_operations=True,
            max_attachment_size_mb=25,
            max_recipients=2000,
        )
        
        self._client: httpx.AsyncClient | None = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=30.0)
        return self._client
    
    async def _get_headers(self) -> dict[str, str]:
        """Get request headers with auth."""
        if not self._config.access_token:
            raise ValueError("No access token configured")
        
        return {
            "Authorization": f"Bearer {self._config.access_token}",
            "Content-Type": "application/json",
        }
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
        json_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make authenticated Gmail API request."""
        client = await self._get_client()
        headers = await self._get_headers()
        
        url = f"{GMAIL_API_BASE}/users/me{endpoint}"
        
        try:
            response = await client.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=json_data,
            )
            response.raise_for_status()
            
            if response.status_code == 204:
                return {}
            
            return response.json()
            
        except httpx.HTTPStatusError as e:
            logger.error(
                "Gmail API error",
                endpoint=endpoint,
                status_code=e.response.status_code,
                error=e.response.text,
            )
            raise
    
    # =========================================================================
    # Authentication
    # =========================================================================
    
    async def authenticate(self) -> bool:
        """Verify authentication with Gmail."""
        try:
            client = await self._get_client()
            headers = await self._get_headers()
            
            # Fetch user info
            response = await client.get(
                GOOGLE_USERINFO_URL,
                headers=headers,
            )
            response.raise_for_status()
            user_info = response.json()
            
            self._config.email_address = user_info.get("email", "")
            self._config.display_name = user_info.get("name")
            
            logger.info("Authenticated with Gmail", email=self._config.email_address)
            return True
            
        except Exception as e:
            logger.error("Gmail authentication failed", error=str(e))
            return False
    
    async def refresh_auth(self) -> bool:
        """Refresh OAuth tokens."""
        if not self._config.refresh_token or not self.client_id or not self.client_secret:
            logger.warning("Cannot refresh: missing credentials")
            return False
        
        try:
            client = await self._get_client()
            response = await client.post(
                GOOGLE_OAUTH_TOKEN_URL,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "refresh_token": self._config.refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            response.raise_for_status()
            data = response.json()
            
            self._config.access_token = data["access_token"]
            if "refresh_token" in data:
                self._config.refresh_token = data["refresh_token"]
            
            logger.info("Refreshed Gmail tokens")
            return True
            
        except Exception as e:
            logger.error("Token refresh failed", error=str(e))
            return False
    
    async def is_authenticated(self) -> bool:
        """Check if authenticated."""
        return bool(self._config.access_token)
    
    # =========================================================================
    # Messages
    # =========================================================================
    
    def _parse_message(self, msg: dict[str, Any], full: bool = False) -> UnifiedMessage:
        """Parse Gmail message to unified format."""
        msg_id = msg.get("id", "")
        thread_id = msg.get("threadId")
        
        # Parse headers
        headers = {}
        payload = msg.get("payload", {})
        for header in payload.get("headers", []):
            name = header.get("name", "").lower()
            headers[name] = header.get("value", "")
        
        # Parse sender
        from_header = headers.get("from", "")
        from_email = ""
        from_name = ""
        if "<" in from_header:
            parts = from_header.split("<")
            from_name = parts[0].strip().strip('"')
            from_email = parts[1].rstrip(">")
        else:
            from_email = from_header
        
        # Parse recipients
        def parse_recipients(header: str) -> list[dict[str, str]]:
            if not header:
                return []
            recipients = []
            for addr in header.split(","):
                addr = addr.strip()
                if "<" in addr:
                    parts = addr.split("<")
                    name = parts[0].strip().strip('"')
                    email = parts[1].rstrip(">")
                else:
                    name = ""
                    email = addr
                recipients.append({"email": email, "name": name})
            return recipients
        
        to_recipients = parse_recipients(headers.get("to", ""))
        cc_recipients = parse_recipients(headers.get("cc", ""))
        
        # Parse date
        internal_date = msg.get("internalDate")
        received_at = None
        if internal_date:
            received_at = datetime.fromtimestamp(int(internal_date) / 1000, UTC)
        
        # Parse body
        body_text = ""
        body_html = ""
        if full and payload:
            body_text, body_html = self._extract_body(payload)
        
        # Parse labels
        labels = msg.get("labelIds", [])
        is_read = "UNREAD" not in labels
        is_draft = "DRAFT" in labels
        
        return UnifiedMessage(
            id=f"google:{msg_id}",
            provider_type=ProviderType.GOOGLE,
            provider_message_id=msg_id,
            thread_id=thread_id,
            subject=headers.get("subject", ""),
            from_email=from_email,
            from_name=from_name,
            to_recipients=to_recipients,
            cc_recipients=cc_recipients,
            received_at=received_at,
            body_text=body_text,
            body_html=body_html,
            body_preview=msg.get("snippet", ""),
            is_read=is_read,
            is_draft=is_draft,
            labels=labels,
            has_attachments=bool(payload.get("parts", [])),
        )
    
    def _extract_body(self, payload: dict[str, Any]) -> tuple[str, str]:
        """Extract text and HTML body from payload."""
        body_text = ""
        body_html = ""
        
        def process_part(part: dict[str, Any]) -> None:
            nonlocal body_text, body_html
            mime_type = part.get("mimeType", "")
            body_data = part.get("body", {}).get("data", "")
            
            if body_data:
                decoded = base64.urlsafe_b64decode(body_data).decode("utf-8", errors="ignore")
                if mime_type == "text/plain" and not body_text:
                    body_text = decoded
                elif mime_type == "text/html" and not body_html:
                    body_html = decoded
            
            # Process nested parts
            for nested in part.get("parts", []):
                process_part(nested)
        
        process_part(payload)
        return body_text, body_html
    
    async def get_messages(
        self,
        folder_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
        include_body: bool = False,
    ) -> list[UnifiedMessage]:
        """Get messages from Gmail."""
        # Build query
        q = ""
        if folder_id:
            q = f"label:{folder_id}"
        
        # List message IDs
        params = {
            "maxResults": limit,
            "q": q or "in:inbox",
        }
        if offset > 0:
            # Gmail uses pageToken, not offset
            # For simplicity, we'll just fetch and skip
            params["maxResults"] = limit + offset
        
        result = await self._request("GET", "/messages", params=params)
        message_refs = result.get("messages", [])[offset:offset+limit]
        
        # Fetch full messages
        messages = []
        for ref in message_refs:
            msg_id = ref["id"]
            format_param = "full" if include_body else "metadata"
            msg_data = await self._request(
                "GET",
                f"/messages/{msg_id}",
                params={"format": format_param},
            )
            messages.append(self._parse_message(msg_data, full=include_body))
        
        return messages
    
    async def get_message(
        self,
        message_id: str,
        include_body: bool = True,
    ) -> UnifiedMessage:
        """Get a single message."""
        if message_id.startswith("google:"):
            message_id = message_id[7:]
        
        msg_data = await self._request(
            "GET",
            f"/messages/{message_id}",
            params={"format": "full" if include_body else "metadata"},
        )
        return self._parse_message(msg_data, full=include_body)
    
    async def search_messages(
        self,
        query: str,
        limit: int = 50,
    ) -> list[UnifiedMessage]:
        """Search messages using Gmail search syntax."""
        result = await self._request(
            "GET",
            "/messages",
            params={"q": query, "maxResults": limit},
        )
        
        messages = []
        for ref in result.get("messages", []):
            msg_data = await self._request(
                "GET",
                f"/messages/{ref['id']}",
                params={"format": "metadata"},
            )
            messages.append(self._parse_message(msg_data))
        
        return messages
    
    async def mark_read(
        self,
        message_id: str,
        is_read: bool = True,
    ) -> None:
        """Mark message as read/unread."""
        if message_id.startswith("google:"):
            message_id = message_id[7:]
        
        if is_read:
            await self._request(
                "POST",
                f"/messages/{message_id}/modify",
                json_data={"removeLabelIds": ["UNREAD"]},
            )
        else:
            await self._request(
                "POST",
                f"/messages/{message_id}/modify",
                json_data={"addLabelIds": ["UNREAD"]},
            )
    
    async def move_message(
        self,
        message_id: str,
        folder_id: str,
    ) -> str:
        """Move message (apply label)."""
        if message_id.startswith("google:"):
            message_id = message_id[7:]
        
        await self._request(
            "POST",
            f"/messages/{message_id}/modify",
            json_data={
                "addLabelIds": [folder_id],
                "removeLabelIds": ["INBOX"],
            },
        )
        return f"google:{message_id}"
    
    async def delete_message(
        self,
        message_id: str,
        permanent: bool = False,
    ) -> None:
        """Delete message."""
        if message_id.startswith("google:"):
            message_id = message_id[7:]
        
        if permanent:
            await self._request("DELETE", f"/messages/{message_id}")
        else:
            await self._request(
                "POST",
                f"/messages/{message_id}/trash",
            )
    
    # =========================================================================
    # Drafts
    # =========================================================================
    
    def _create_message_raw(
        self,
        to: list[str],
        subject: str,
        body: str,
        cc: list[str] | None = None,
        body_type: str = "html",
    ) -> str:
        """Create raw RFC 2822 message."""
        if body_type == "html":
            msg = MIMEMultipart("alternative")
            msg.attach(MIMEText(body, "html"))
        else:
            msg = MIMEText(body, "plain")
        
        msg["To"] = ", ".join(to)
        msg["Subject"] = subject
        if cc:
            msg["Cc"] = ", ".join(cc)
        
        return base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
    
    async def create_draft(
        self,
        subject: str,
        body: str,
        to_recipients: list[str],
        cc_recipients: list[str] | None = None,
        body_type: str = "html",
    ) -> UnifiedMessage:
        """Create a draft."""
        raw = self._create_message_raw(to_recipients, subject, body, cc_recipients, body_type)
        
        result = await self._request(
            "POST",
            "/drafts",
            json_data={"message": {"raw": raw}},
        )
        
        # Fetch the created draft
        draft_id = result["id"]
        msg_id = result["message"]["id"]
        msg_data = await self._request(
            "GET",
            f"/messages/{msg_id}",
            params={"format": "full"},
        )
        
        return self._parse_message(msg_data, full=True)
    
    async def update_draft(
        self,
        draft_id: str,
        subject: str | None = None,
        body: str | None = None,
        to_recipients: list[str] | None = None,
    ) -> UnifiedMessage:
        """Update a draft."""
        # Gmail requires full message replacement for draft updates
        # Fetch existing draft first
        existing = await self.get_message(draft_id, include_body=True)
        
        raw = self._create_message_raw(
            to_recipients or [r["email"] for r in existing.to_recipients],
            subject or existing.subject,
            body or existing.body_html or existing.body_text,
        )
        
        if draft_id.startswith("google:"):
            draft_id = draft_id[7:]
        
        result = await self._request(
            "PUT",
            f"/drafts/{draft_id}",
            json_data={"message": {"raw": raw}},
        )
        
        msg_id = result["message"]["id"]
        msg_data = await self._request(
            "GET",
            f"/messages/{msg_id}",
            params={"format": "full"},
        )
        
        return self._parse_message(msg_data, full=True)
    
    async def send_draft(
        self,
        draft_id: str,
    ) -> str:
        """Send a draft."""
        if draft_id.startswith("google:"):
            draft_id = draft_id[7:]
        
        result = await self._request(
            "POST",
            f"/drafts/{draft_id}/send",
        )
        
        return f"google:{result.get('id', draft_id)}"
    
    # =========================================================================
    # Folders (Labels)
    # =========================================================================
    
    async def get_folders(self) -> list[UnifiedFolder]:
        """Get all labels."""
        result = await self._request("GET", "/labels")
        
        labels = []
        for label in result.get("labels", []):
            label_id = label.get("id", "")
            name = label.get("name", "")
            label_type = label.get("type", "user")
            
            labels.append(UnifiedFolder(
                id=label_id,
                name=name,
                provider_type=ProviderType.GOOGLE,
                is_inbox=label_id == "INBOX",
                is_drafts=label_id == "DRAFT",
                is_sent=label_id == "SENT",
                is_trash=label_id == "TRASH",
                is_spam=label_id == "SPAM",
                is_system=label_type == "system",
                total_count=label.get("messagesTotal", 0),
                unread_count=label.get("messagesUnread", 0),
            ))
        
        return labels
    
    async def create_folder(
        self,
        name: str,
        parent_id: str | None = None,
    ) -> UnifiedFolder:
        """Create a label."""
        result = await self._request(
            "POST",
            "/labels",
            json_data={"name": name},
        )
        
        return UnifiedFolder(
            id=result["id"],
            name=result.get("name", name),
            provider_type=ProviderType.GOOGLE,
        )
    
    # =========================================================================
    # Cleanup
    # =========================================================================
    
    async def close(self) -> None:
        """Close connections."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None
