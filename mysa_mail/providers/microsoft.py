"""Microsoft 365 Email Provider.

Wraps the existing Microsoft Graph client to implement
the unified provider interface.
"""

from datetime import datetime, UTC
from typing import Any

from mysa_mail.providers.base import (
    BaseProvider,
    ProviderType,
    ProviderConfig,
    ProviderCapabilities,
    UnifiedMessage,
    UnifiedFolder,
)
from mysa_mail.services.graph_client import GraphClient
from mysa_mail.services.auth import AuthService, get_auth_service
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class MicrosoftProvider(BaseProvider):
    """
    Microsoft 365 email provider using Graph API.
    
    Wraps the existing GraphClient to provide the unified interface.
    """
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        
        # Enhanced capabilities for Microsoft
        self._capabilities = ProviderCapabilities(
            can_read_emails=True,
            can_send_emails=True,
            can_create_drafts=True,
            can_delete_emails=True,
            can_move_emails=True,
            can_search=True,
            can_create_folders=True,
            can_manage_labels=True,  # Categories
            has_calendar=True,
            can_read_calendar=True,
            can_write_calendar=True,
            has_contacts=True,
            can_read_contacts=True,
            supports_push_notifications=True,  # Webhooks
            supports_delta_sync=True,
            supports_batch_operations=True,
            max_attachment_size_mb=150,  # With large file upload
            max_recipients=500,
        )
        
        self._graph: GraphClient | None = None
        self._auth: AuthService | None = None
    
    def _get_graph(self) -> GraphClient:
        """Get or create Graph client."""
        if self._graph is None:
            if self._config.access_token:
                # Use direct token if provided
                self._graph = GraphClient.from_access_token(self._config.access_token)
            else:
                # Use auth service
                self._auth = get_auth_service()
                self._graph = GraphClient(self._auth)
        return self._graph
    
    # =========================================================================
    # Authentication
    # =========================================================================
    
    async def authenticate(self) -> bool:
        """Authenticate with Microsoft Graph."""
        try:
            graph = self._get_graph()
            # Verify by fetching user profile
            user = await graph.get_me()
            self._config.email_address = user.get("mail") or user.get("userPrincipalName", "")
            self._config.display_name = user.get("displayName")
            logger.info("Authenticated with Microsoft", email=self._config.email_address)
            return True
        except Exception as e:
            logger.error("Microsoft authentication failed", error=str(e))
            return False
    
    async def refresh_auth(self) -> bool:
        """Refresh Microsoft tokens."""
        if self._auth:
            try:
                await self._auth.get_access_token()  # This refreshes if needed
                return True
            except Exception:
                return False
        return True  # Using direct token
    
    async def is_authenticated(self) -> bool:
        """Check if authenticated."""
        if self._auth:
            return self._auth.is_authenticated()
        return self._config.access_token is not None
    
    # =========================================================================
    # Messages
    # =========================================================================
    
    def _message_to_unified(self, msg: Any) -> UnifiedMessage:
        """Convert Graph message to unified format."""
        # Handle both EmailMessage objects and dicts
        if hasattr(msg, 'id'):
            # EmailMessage object
            return UnifiedMessage(
                id=f"ms:{msg.id}",
                provider_type=ProviderType.MICROSOFT,
                provider_message_id=msg.id,
                thread_id=msg.conversation_id,
                subject=msg.subject or "",
                from_email=msg.from_address.email if msg.from_address else "",
                from_name=msg.from_address.name if msg.from_address else "",
                to_recipients=[
                    {"email": r.email_address.address, "name": r.email_address.name or ""}
                    for r in (msg.to_recipients or [])
                    if r.email_address
                ],
                cc_recipients=[
                    {"email": r.email_address.address, "name": r.email_address.name or ""}
                    for r in (msg.cc_recipients or [])
                    if r.email_address
                ],
                received_at=msg.received_at,
                body_preview=msg.body_preview or "",
                body_html=msg.body_content or "",
                is_read=msg.is_read,
                is_draft=msg.is_draft,
                importance=msg.importance or "normal",
                has_attachments=msg.has_attachments,
                categories=list(msg.categories) if msg.categories else [],
                web_link=msg.web_link,
            )
        else:
            # Dict from raw API
            from_data = msg.get("from", {}).get("emailAddress", {})
            return UnifiedMessage(
                id=f"ms:{msg.get('id', '')}",
                provider_type=ProviderType.MICROSOFT,
                provider_message_id=msg.get("id", ""),
                thread_id=msg.get("conversationId"),
                subject=msg.get("subject", ""),
                from_email=from_data.get("address", ""),
                from_name=from_data.get("name", ""),
                to_recipients=[
                    {"email": r.get("emailAddress", {}).get("address", ""),
                     "name": r.get("emailAddress", {}).get("name", "")}
                    for r in msg.get("toRecipients", [])
                ],
                received_at=datetime.fromisoformat(
                    msg.get("receivedDateTime", "").replace("Z", "+00:00")
                ) if msg.get("receivedDateTime") else None,
                body_preview=msg.get("bodyPreview", ""),
                body_html=msg.get("body", {}).get("content", ""),
                is_read=msg.get("isRead", False),
                is_draft=msg.get("isDraft", False),
                importance=msg.get("importance", "normal"),
                has_attachments=msg.get("hasAttachments", False),
                categories=msg.get("categories", []),
                web_link=msg.get("webLink"),
            )
    
    async def get_messages(
        self,
        folder_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
        include_body: bool = False,
    ) -> list[UnifiedMessage]:
        """Get messages from Microsoft."""
        graph = self._get_graph()
        messages = await graph.get_inbox_messages(
            limit=limit,
            skip=offset,
            include_body=include_body,
        )
        return [self._message_to_unified(m) for m in messages]
    
    async def get_message(
        self,
        message_id: str,
        include_body: bool = True,
    ) -> UnifiedMessage:
        """Get a single message."""
        # Strip provider prefix if present
        if message_id.startswith("ms:"):
            message_id = message_id[3:]
        
        graph = self._get_graph()
        msg = await graph.get_message(message_id, include_body=include_body)
        return self._message_to_unified(msg)
    
    async def search_messages(
        self,
        query: str,
        limit: int = 50,
    ) -> list[UnifiedMessage]:
        """Search messages."""
        graph = self._get_graph()
        messages = await graph.search_messages(query, limit=limit)
        return [self._message_to_unified(m) for m in messages]
    
    async def mark_read(
        self,
        message_id: str,
        is_read: bool = True,
    ) -> None:
        """Mark message as read/unread."""
        if message_id.startswith("ms:"):
            message_id = message_id[3:]
        
        graph = self._get_graph()
        await graph.mark_as_read(message_id, is_read=is_read)
    
    async def move_message(
        self,
        message_id: str,
        folder_id: str,
    ) -> str:
        """Move message to folder."""
        if message_id.startswith("ms:"):
            message_id = message_id[3:]
        
        graph = self._get_graph()
        new_id = await graph.move_message(message_id, folder_id)
        return f"ms:{new_id}"
    
    async def delete_message(
        self,
        message_id: str,
        permanent: bool = False,
    ) -> None:
        """Delete message."""
        if message_id.startswith("ms:"):
            message_id = message_id[3:]
        
        graph = self._get_graph()
        if permanent:
            await graph.delete_message(message_id)
        else:
            # Soft delete - move to deleted items
            await graph.move_message(message_id, "deleteditems")
    
    # =========================================================================
    # Drafts
    # =========================================================================
    
    async def create_draft(
        self,
        subject: str,
        body: str,
        to_recipients: list[str],
        cc_recipients: list[str] | None = None,
        body_type: str = "html",
    ) -> UnifiedMessage:
        """Create a draft."""
        graph = self._get_graph()
        
        # Build message data
        message_data = {
            "subject": subject,
            "body": {
                "contentType": body_type.capitalize(),
                "content": body,
            },
            "toRecipients": [
                {"emailAddress": {"address": email}}
                for email in to_recipients
            ],
        }
        
        if cc_recipients:
            message_data["ccRecipients"] = [
                {"emailAddress": {"address": email}}
                for email in cc_recipients
            ]
        
        result = await graph._request("POST", "/me/messages", json_data=message_data)
        return self._message_to_unified(result)
    
    async def update_draft(
        self,
        draft_id: str,
        subject: str | None = None,
        body: str | None = None,
        to_recipients: list[str] | None = None,
    ) -> UnifiedMessage:
        """Update a draft."""
        if draft_id.startswith("ms:"):
            draft_id = draft_id[3:]
        
        graph = self._get_graph()
        
        update_data: dict[str, Any] = {}
        if subject is not None:
            update_data["subject"] = subject
        if body is not None:
            update_data["body"] = {"contentType": "Html", "content": body}
        if to_recipients is not None:
            update_data["toRecipients"] = [
                {"emailAddress": {"address": email}}
                for email in to_recipients
            ]
        
        result = await graph._request(
            "PATCH",
            f"/me/messages/{draft_id}",
            json_data=update_data,
        )
        return self._message_to_unified(result)
    
    async def send_draft(
        self,
        draft_id: str,
    ) -> str:
        """Send a draft."""
        if draft_id.startswith("ms:"):
            draft_id = draft_id[3:]
        
        graph = self._get_graph()
        await graph._request("POST", f"/me/messages/{draft_id}/send")
        return draft_id  # Message ID doesn't change
    
    # =========================================================================
    # Folders
    # =========================================================================
    
    async def get_folders(self) -> list[UnifiedFolder]:
        """Get all folders."""
        graph = self._get_graph()
        folders = await graph.get_mail_folders()
        
        return [
            UnifiedFolder(
                id=f["id"],
                name=f.get("displayName", ""),
                provider_type=ProviderType.MICROSOFT,
                parent_id=f.get("parentFolderId"),
                is_inbox=f.get("displayName", "").lower() == "inbox",
                is_drafts=f.get("displayName", "").lower() == "drafts",
                is_sent=f.get("displayName", "").lower() in ("sent items", "sent"),
                is_trash=f.get("displayName", "").lower() in ("deleted items", "trash"),
                is_spam=f.get("displayName", "").lower() in ("junk email", "spam"),
                total_count=f.get("totalItemCount", 0),
                unread_count=f.get("unreadItemCount", 0),
            )
            for f in folders
        ]
    
    async def create_folder(
        self,
        name: str,
        parent_id: str | None = None,
    ) -> UnifiedFolder:
        """Create a folder."""
        graph = self._get_graph()
        folder = await graph.create_mail_folder(name, parent_folder_id=parent_id)
        
        return UnifiedFolder(
            id=folder["id"],
            name=folder.get("displayName", name),
            provider_type=ProviderType.MICROSOFT,
            parent_id=parent_id,
        )
    
    # =========================================================================
    # Cleanup
    # =========================================================================
    
    async def close(self) -> None:
        """Close connections."""
        if self._graph:
            await self._graph.close()
            self._graph = None
