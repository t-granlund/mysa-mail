"""Microsoft Graph Email Operations Service.

This module provides high-level email operations using Microsoft Graph API.
All operations are designed to be REVERSIBLE - no send or permanent delete.

⚠️  SAFETY CONSTRAINTS:
    - NO send_message() - We create drafts only
    - NO permanent_delete() - Only soft delete (move to trash)
    - All operations are auditable and reversible

Example:
    >>> from mysa_mail.services.email_service import EmailService
    >>> async with EmailService(auth_service) as service:
    ...     messages = await service.list_messages(limit=50)
    ...     await service.mark_read(messages[0].id, is_read=True)
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum, auto
from typing import Any

import httpx

from mysa_mail.models.email import EmailAddress, EmailMessage
from mysa_mail.services.auth import AuthService
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

# Microsoft Graph API base URL
GRAPH_API_BASE = "https://graph.microsoft.com/v1.0"


class FlagStatus(StrEnum):
    """Email flag status options."""

    NOT_FLAGGED = "notFlagged"
    FLAGGED = "flagged"
    COMPLETE = "complete"


class MessageImportance(StrEnum):
    """Email importance levels."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


@dataclass
class MessageListResult:
    """Result of listing messages with pagination info.

    Attributes:
        messages: List of email messages.
        total_count: Total available (if known).
        next_link: OData next page link.
        has_more: Whether more results exist.
    """

    messages: list[EmailMessage]
    total_count: int | None = None
    next_link: str | None = None
    has_more: bool = False


@dataclass
class SearchResult:
    """Result of a message search.

    Attributes:
        messages: Matching messages.
        query: Original search query.
        folders_searched: Folders that were searched.
        total_matches: Total matches found.
    """

    messages: list[EmailMessage]
    query: str
    folders_searched: list[str]
    total_matches: int


@dataclass
class GroupConversation:
    """Microsoft 365 Group conversation.

    Attributes:
        id: Conversation ID.
        topic: Conversation topic/subject.
        preview: Preview text.
        has_attachments: Whether any message has attachments.
        last_delivered_at: When last message was delivered.
        unique_senders: List of unique sender names.
    """

    id: str
    topic: str
    preview: str
    has_attachments: bool
    last_delivered_at: datetime
    unique_senders: list[str]


class EmailServiceError(Exception):
    """Raised when an email operation fails."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class EmailService:
    """High-level email operations service.

    Provides safe, auditable email operations through Microsoft Graph.
    All operations are reversible - no permanent deletions or sends.

    ⚠️  INTENTIONALLY NOT IMPLEMENTED:
        - send_message() - Use create_draft() instead
        - permanent_delete() - Use soft_delete() which moves to trash

    Attributes:
        auth: Authentication service.
        _client: HTTP client for API calls.
    """

    # Default fields for message queries
    DEFAULT_FIELDS = [
        "id",
        "conversationId",
        "internetMessageId",
        "subject",
        "bodyPreview",
        "body",
        "from",
        "toRecipients",
        "ccRecipients",
        "receivedDateTime",
        "sentDateTime",
        "importance",
        "hasAttachments",
        "isRead",
        "isDraft",
        "categories",
        "flag",
        "webLink",
    ]

    # Well-known folder names
    FOLDER_INBOX = "inbox"
    FOLDER_DRAFTS = "drafts"
    FOLDER_SENT = "sentitems"
    FOLDER_DELETED = "deleteditems"
    FOLDER_ARCHIVE = "archive"
    FOLDER_JUNK = "junkemail"

    def __init__(self, auth_service: AuthService) -> None:
        """Initialize email service.

        Args:
            auth_service: Authentication service for token management.
        """
        self.auth = auth_service
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=GRAPH_API_BASE,
                timeout=30.0,
            )
        return self._client

    async def _get_headers(self) -> dict[str, str]:
        """Get request headers with authorization."""
        token = await self.auth.get_access_token()
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Prefer": 'outlook.body-content-type="text"',
        }

    async def _request(
        self,
        method: str,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
        json_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make authenticated Graph API request."""
        client = await self._get_client()
        headers = await self._get_headers()

        try:
            response = await client.request(
                method=method,
                url=endpoint,
                headers=headers,
                params=params,
                json=json_data,
            )
            response.raise_for_status()

            if response.status_code == 204:
                return {}

            return response.json()  # type: ignore[no-any-return]

        except httpx.HTTPStatusError as e:
            logger.error(
                "Graph API error",
                endpoint=endpoint,
                status_code=e.response.status_code,
                error=e.response.text,
            )
            raise EmailServiceError(
                f"API error: {e.response.text}",
                status_code=e.response.status_code,
            ) from e
        except httpx.RequestError as e:
            logger.error("Request error", endpoint=endpoint, error=str(e))
            raise EmailServiceError(f"Request failed: {e}") from e

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def __aenter__(self) -> "EmailService":
        """Async context manager entry."""
        return self

    async def __aexit__(self, *args: object) -> None:
        """Async context manager exit."""
        await self.close()

    # =========================================================================
    # LIST OPERATIONS
    # =========================================================================

    async def list_messages(
        self,
        folder_id: str = FOLDER_INBOX,
        *,
        top: int = 50,
        skip: int = 0,
        filter_query: str | None = None,
        order_by: str = "receivedDateTime desc",
        select_fields: list[str] | None = None,
    ) -> MessageListResult:
        """List messages from a folder with pagination.

        Args:
            folder_id: Folder ID or well-known name (inbox, drafts, etc.).
            top: Maximum messages per page (max 100).
            skip: Number of messages to skip.
            filter_query: OData filter expression.
            order_by: Sort order.
            select_fields: Fields to select (uses defaults if None).

        Returns:
            MessageListResult with messages and pagination info.
        """
        fields = select_fields or self.DEFAULT_FIELDS

        params: dict[str, Any] = {
            "$select": ",".join(fields),
            "$top": min(top, 100),
            "$skip": skip,
            "$orderby": order_by,
            "$count": "true",
        }

        if filter_query:
            params["$filter"] = filter_query

        endpoint = f"/me/mailFolders/{folder_id}/messages"
        result = await self._request("GET", endpoint, params=params)

        messages = [EmailMessage.from_graph(m) for m in result.get("value", [])]
        next_link = result.get("@odata.nextLink")

        logger.debug(
            "Listed messages",
            folder=folder_id,
            count=len(messages),
            has_more=next_link is not None,
        )

        return MessageListResult(
            messages=messages,
            total_count=result.get("@odata.count"),
            next_link=next_link,
            has_more=next_link is not None,
        )

    async def get_message(
        self,
        message_id: str,
        *,
        include_headers: bool = False,
    ) -> EmailMessage:
        """Get a single message by ID with full details.

        Args:
            message_id: Microsoft Graph message ID.
            include_headers: Whether to include internet headers.

        Returns:
            Full EmailMessage with body content.
        """
        fields = list(self.DEFAULT_FIELDS)
        if include_headers:
            fields.append("internetMessageHeaders")

        params = {"$select": ",".join(fields)}
        result = await self._request("GET", f"/me/messages/{message_id}", params=params)

        return EmailMessage.from_graph(result)

    # =========================================================================
    # UPDATE OPERATIONS (All Reversible)
    # =========================================================================

    async def move_message(
        self,
        message_id: str,
        destination_folder_id: str,
    ) -> str:
        """Move a message to a different folder.

        This is a REVERSIBLE operation - messages can be moved back.

        Args:
            message_id: Message ID to move.
            destination_folder_id: Target folder ID or well-known name.

        Returns:
            New message ID after move (may change).
        """
        result = await self._request(
            "POST",
            f"/me/messages/{message_id}/move",
            json_data={"destinationId": destination_folder_id},
        )

        new_id = str(result.get("id", message_id))
        logger.info(
            "Moved message",
            message_id=message_id,
            new_id=new_id,
            destination=destination_folder_id,
        )
        return new_id

    async def update_categories(
        self,
        message_id: str,
        categories: list[str],
    ) -> None:
        """Set categories on a message.

        This REPLACES existing categories. To add/remove, get current first.

        Args:
            message_id: Message ID to update.
            categories: List of category names to apply.
        """
        await self._request(
            "PATCH",
            f"/me/messages/{message_id}",
            json_data={"categories": categories},
        )
        logger.info("Updated categories", message_id=message_id, categories=categories)

    async def add_category(
        self,
        message_id: str,
        category: str,
    ) -> list[str]:
        """Add a category to a message (preserving existing).

        Args:
            message_id: Message ID to update.
            category: Category name to add.

        Returns:
            Updated list of categories.
        """
        message = await self.get_message(message_id)
        categories = list(message.categories)
        if category not in categories:
            categories.append(category)
            await self.update_categories(message_id, categories)
        return categories

    async def remove_category(
        self,
        message_id: str,
        category: str,
    ) -> list[str]:
        """Remove a category from a message.

        Args:
            message_id: Message ID to update.
            category: Category name to remove.

        Returns:
            Updated list of categories.
        """
        message = await self.get_message(message_id)
        categories = [c for c in message.categories if c != category]
        await self.update_categories(message_id, categories)
        return categories

    async def mark_read(
        self,
        message_id: str,
        is_read: bool = True,
    ) -> None:
        """Mark a message as read or unread.

        Args:
            message_id: Message ID to update.
            is_read: True to mark as read, False for unread.
        """
        await self._request(
            "PATCH",
            f"/me/messages/{message_id}",
            json_data={"isRead": is_read},
        )
        logger.debug("Marked message", message_id=message_id, is_read=is_read)

    async def mark_read_batch(
        self,
        message_ids: list[str],
        is_read: bool = True,
    ) -> int:
        """Mark multiple messages as read/unread.

        Args:
            message_ids: List of message IDs to update.
            is_read: True to mark as read, False for unread.

        Returns:
            Number of messages successfully updated.
        """
        success_count = 0
        for msg_id in message_ids:
            try:
                await self.mark_read(msg_id, is_read)
                success_count += 1
            except EmailServiceError as e:
                logger.warning("Failed to mark message", message_id=msg_id, error=str(e))
        return success_count

    async def flag_message(
        self,
        message_id: str,
        flag_status: FlagStatus,
    ) -> None:
        """Set the flag status on a message.

        Args:
            message_id: Message ID to update.
            flag_status: Flag status to set.
        """
        flag_data: dict[str, Any] = {"flagStatus": flag_status.value}

        # If setting to flagged, can optionally set due date
        # For now, just set the status

        await self._request(
            "PATCH",
            f"/me/messages/{message_id}",
            json_data={"flag": flag_data},
        )
        logger.info("Flagged message", message_id=message_id, flag_status=flag_status.value)

    async def set_importance(
        self,
        message_id: str,
        importance: MessageImportance,
    ) -> None:
        """Set the importance level of a message.

        Args:
            message_id: Message ID to update.
            importance: Importance level to set.
        """
        await self._request(
            "PATCH",
            f"/me/messages/{message_id}",
            json_data={"importance": importance.value},
        )
        logger.debug("Set importance", message_id=message_id, importance=importance.value)

    # =========================================================================
    # DRAFT OPERATIONS (NO SEND!)
    # =========================================================================

    async def create_draft(
        self,
        subject: str,
        body: str,
        to_recipients: list[str],
        *,
        cc_recipients: list[str] | None = None,
        reply_to_message_id: str | None = None,
        body_type: str = "text",
        importance: MessageImportance = MessageImportance.NORMAL,
    ) -> EmailMessage:
        """Create a draft message.

        ⚠️  This creates a DRAFT only. Use Outlook to review and send.
        We intentionally do NOT implement send_message().

        Args:
            subject: Email subject.
            body: Email body content.
            to_recipients: List of recipient email addresses.
            cc_recipients: Optional CC recipients.
            reply_to_message_id: If replying, the original message ID.
            body_type: Content type ('text' or 'html').
            importance: Email importance level.

        Returns:
            Created draft EmailMessage.
        """
        # Build recipients
        to_list = [
            {"emailAddress": {"address": email}}
            for email in to_recipients
        ]
        cc_list = [
            {"emailAddress": {"address": email}}
            for email in (cc_recipients or [])
        ]

        message_data: dict[str, Any] = {
            "subject": subject,
            "body": {
                "contentType": body_type.capitalize(),
                "content": body,
            },
            "toRecipients": to_list,
            "importance": importance.value,
        }

        if cc_list:
            message_data["ccRecipients"] = cc_list

        # Create as reply or new message
        if reply_to_message_id:
            # Create reply draft
            result = await self._request(
                "POST",
                f"/me/messages/{reply_to_message_id}/createReply",
            )
            # Update the reply with our content
            draft_id = result["id"]
            result = await self._request(
                "PATCH",
                f"/me/messages/{draft_id}",
                json_data=message_data,
            )
        else:
            # Create new draft
            result = await self._request(
                "POST",
                "/me/messages",
                json_data=message_data,
            )

        draft = EmailMessage.from_graph(result)
        logger.info(
            "Created draft",
            draft_id=draft.id,
            subject=subject,
            recipients=to_recipients,
            is_reply=reply_to_message_id is not None,
        )

        return draft

    async def update_draft(
        self,
        draft_id: str,
        *,
        subject: str | None = None,
        body: str | None = None,
        body_type: str = "text",
    ) -> EmailMessage:
        """Update an existing draft.

        Args:
            draft_id: Draft message ID.
            subject: New subject (if changing).
            body: New body content (if changing).
            body_type: Body content type.

        Returns:
            Updated draft EmailMessage.
        """
        update_data: dict[str, Any] = {}

        if subject is not None:
            update_data["subject"] = subject

        if body is not None:
            update_data["body"] = {
                "contentType": body_type.capitalize(),
                "content": body,
            }

        result = await self._request(
            "PATCH",
            f"/me/messages/{draft_id}",
            json_data=update_data,
        )

        return EmailMessage.from_graph(result)

    async def delete_draft(
        self,
        draft_id: str,
    ) -> None:
        """Delete a draft message.

        This moves the draft to Deleted Items (recoverable).

        Args:
            draft_id: Draft message ID to delete.
        """
        await self._request("DELETE", f"/me/messages/{draft_id}")
        logger.info("Deleted draft", draft_id=draft_id)

    # =========================================================================
    # SOFT DELETE (Reversible)
    # =========================================================================

    async def soft_delete(
        self,
        message_id: str,
    ) -> str:
        """Soft delete a message (move to Deleted Items).

        This is REVERSIBLE - the message can be recovered from trash.
        We intentionally do NOT implement permanent_delete().

        Args:
            message_id: Message ID to delete.

        Returns:
            New message ID in Deleted Items folder.
        """
        new_id = await self.move_message(message_id, self.FOLDER_DELETED)
        logger.info("Soft deleted message", message_id=message_id, new_id=new_id)
        return new_id

    async def restore_from_trash(
        self,
        message_id: str,
        destination_folder: str = FOLDER_INBOX,
    ) -> str:
        """Restore a message from Deleted Items.

        Args:
            message_id: Message ID in Deleted Items.
            destination_folder: Where to restore to.

        Returns:
            New message ID in destination folder.
        """
        new_id = await self.move_message(message_id, destination_folder)
        logger.info(
            "Restored message from trash",
            message_id=message_id,
            new_id=new_id,
            destination=destination_folder,
        )
        return new_id

    # =========================================================================
    # SEARCH OPERATIONS
    # =========================================================================

    async def search_messages(
        self,
        query: str,
        *,
        folders: list[str] | None = None,
        limit: int = 50,
    ) -> SearchResult:
        """Search messages across folders using KQL.

        Args:
            query: KQL search query.
            folders: Specific folders to search (None = all mail).
            limit: Maximum results.

        Returns:
            SearchResult with matching messages.
        """
        if folders:
            # Search specific folders
            all_messages: list[EmailMessage] = []
            folders_searched: list[str] = []

            for folder in folders:
                params: dict[str, Any] = {
                    "$search": f'"{query}"',
                    "$top": limit,
                    "$select": ",".join(self.DEFAULT_FIELDS[:10]),  # Fewer fields for search
                }

                try:
                    result = await self._request(
                        "GET",
                        f"/me/mailFolders/{folder}/messages",
                        params=params,
                    )
                    messages = [EmailMessage.from_graph(m) for m in result.get("value", [])]
                    all_messages.extend(messages)
                    folders_searched.append(folder)
                except EmailServiceError:
                    logger.warning("Search failed for folder", folder=folder)

            return SearchResult(
                messages=all_messages[:limit],
                query=query,
                folders_searched=folders_searched,
                total_matches=len(all_messages),
            )
        else:
            # Search all mail
            params = {
                "$search": f'"{query}"',
                "$top": limit,
                "$select": ",".join(self.DEFAULT_FIELDS[:10]),
            }

            result = await self._request("GET", "/me/messages", params=params)
            messages = [EmailMessage.from_graph(m) for m in result.get("value", [])]

            return SearchResult(
                messages=messages,
                query=query,
                folders_searched=["all"],
                total_matches=len(messages),
            )

    # =========================================================================
    # M365 GROUP OPERATIONS
    # =========================================================================

    async def list_group_conversations(
        self,
        group_id: str,
        *,
        limit: int = 25,
    ) -> list[GroupConversation]:
        """List conversations in a Microsoft 365 Group.

        Args:
            group_id: M365 Group ID.
            limit: Maximum conversations to return.

        Returns:
            List of GroupConversation objects.
        """
        params = {
            "$top": limit,
            "$orderby": "lastDeliveredDateTime desc",
        }

        result = await self._request(
            "GET",
            f"/groups/{group_id}/conversations",
            params=params,
        )

        conversations: list[GroupConversation] = []
        for conv in result.get("value", []):
            conversations.append(
                GroupConversation(
                    id=conv.get("id", ""),
                    topic=conv.get("topic", ""),
                    preview=conv.get("preview", ""),
                    has_attachments=conv.get("hasAttachments", False),
                    last_delivered_at=datetime.fromisoformat(
                        conv.get("lastDeliveredDateTime", "").replace("Z", "+00:00")
                    ),
                    unique_senders=conv.get("uniqueSenders", []),
                )
            )

        return conversations

    async def get_group_conversation_threads(
        self,
        group_id: str,
        conversation_id: str,
    ) -> list[dict[str, Any]]:
        """Get threads in a group conversation.

        Args:
            group_id: M365 Group ID.
            conversation_id: Conversation ID.

        Returns:
            List of thread data dictionaries.
        """
        result = await self._request(
            "GET",
            f"/groups/{group_id}/conversations/{conversation_id}/threads",
        )
        return result.get("value", [])  # type: ignore[no-any-return]

    # =========================================================================
    # FOLDER OPERATIONS
    # =========================================================================

    async def list_folders(
        self,
        include_hidden: bool = False,
    ) -> list[dict[str, Any]]:
        """List all mail folders.

        Args:
            include_hidden: Whether to include hidden folders.

        Returns:
            List of folder data dictionaries.
        """
        params: dict[str, Any] = {"$top": 100}
        if include_hidden:
            params["includeHiddenFolders"] = "true"

        result = await self._request("GET", "/me/mailFolders", params=params)
        return result.get("value", [])  # type: ignore[no-any-return]

    async def get_folder(
        self,
        folder_id: str,
    ) -> dict[str, Any]:
        """Get folder details.

        Args:
            folder_id: Folder ID or well-known name.

        Returns:
            Folder data dictionary.
        """
        return await self._request("GET", f"/me/mailFolders/{folder_id}")

    async def create_folder(
        self,
        display_name: str,
        parent_folder_id: str | None = None,
    ) -> dict[str, Any]:
        """Create a new mail folder.

        Args:
            display_name: Name for the new folder.
            parent_folder_id: Parent folder ID (None = root level).

        Returns:
            Created folder data.
        """
        endpoint = (
            f"/me/mailFolders/{parent_folder_id}/childFolders"
            if parent_folder_id
            else "/me/mailFolders"
        )

        result = await self._request(
            "POST",
            endpoint,
            json_data={"displayName": display_name},
        )

        logger.info("Created folder", name=display_name, parent=parent_folder_id)
        return result

    async def get_or_create_folder(
        self,
        display_name: str,
    ) -> dict[str, Any]:
        """Get existing folder or create new one.

        Args:
            display_name: Folder name to find or create.

        Returns:
            Folder data (existing or new).
        """
        folders = await self.list_folders()
        for folder in folders:
            if folder.get("displayName", "").lower() == display_name.lower():
                return folder

        return await self.create_folder(display_name)
