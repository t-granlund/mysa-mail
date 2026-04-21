"""Microsoft Graph API client wrapper.

This module provides an async HTTP client for Microsoft Graph API operations,
with support for email fetching, folder management, and message updates.

Example:
    >>> from mysa_mail.services.graph_client import get_graph_client
    >>> client = get_graph_client()
    >>> messages = await client.get_inbox_messages(limit=50)
    >>> for msg in messages:
    ...     print(msg.subject)
"""

import re
from functools import lru_cache
from typing import Any

import httpx

# Microsoft Graph ID pattern - alphanumeric, underscores, hyphens, equals only
# This covers base64-encoded IDs used by Microsoft Graph
GRAPH_ID_PATTERN = re.compile(r"^[A-Za-z0-9_=-]+$")


def escape_odata_string(value: str) -> str:
    """Escape single quotes for OData filter strings.

    OData uses single quotes for string literals. A single quote in the value
    must be escaped by doubling it.

    Args:
        value: The string value to escape.

    Returns:
        Escaped string safe for use in OData filter expressions.
    """
    if value is None:
        return ""
    return str(value).replace("'", "''")


def validate_graph_id(value: str, field_name: str = "ID") -> str:
    """Validate that a value is a safe Microsoft Graph ID.

    Microsoft Graph IDs are typically base64-encoded strings containing
    only alphanumeric characters, underscores, hyphens, and equals signs.

    Args:
        value: The ID value to validate.
        field_name: Name of the field for error messages.

    Returns:
        The validated ID value.

    Raises:
        ValueError: If the ID contains potentially dangerous characters.
    """
    if not value:
        raise ValueError(f"{field_name} cannot be empty")
    if not GRAPH_ID_PATTERN.match(value):
        raise ValueError(f"Invalid {field_name} format")
    return value


from mysa_mail.models.email import EmailMessage
from mysa_mail.services.auth import AuthService, get_auth_service
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

# Microsoft Graph API base URL
GRAPH_API_BASE = "https://graph.microsoft.com/v1.0"

# Default fields to select for messages
DEFAULT_MESSAGE_FIELDS = [
    "id",
    "conversationId",
    "internetMessageId",
    "subject",
    "bodyPreview",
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
    "webLink",
]


class GraphClientError(Exception):
    """Raised when a Graph API request fails."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        """Initialize the error.

        Args:
            message: Error message.
            status_code: HTTP status code if applicable.
        """
        super().__init__(message)
        self.status_code = status_code


class GraphClient:
    """Async Microsoft Graph API client.

    Provides methods for common email operations including fetching messages,
    updating read status, moving messages, and managing categories.

    Attributes:
        auth: Authentication service for obtaining tokens.
        _client: Underlying httpx async client.
        _direct_token: Pre-obtained access token (from frontend).
    """

    def __init__(self, auth_service: AuthService | None = None) -> None:
        """Initialize Graph client.

        Args:
            auth_service: Authentication service. Uses default if not provided.
        """
        self.auth = auth_service or get_auth_service()
        self._client: httpx.AsyncClient | None = None
        self._direct_token: str | None = None

    @classmethod
    def from_access_token(cls, token: str) -> "GraphClient":
        """Create client with a pre-obtained access token (from frontend).

        This factory method creates a GraphClient that uses the provided
        access token directly, bypassing the local AuthService token cache.
        This is useful when the frontend has already authenticated and
        sends the token in the Authorization header.

        Args:
            token: Pre-obtained Microsoft Graph access token.

        Returns:
            GraphClient configured to use the provided token.
        """
        instance = cls.__new__(cls)
        instance.auth = None
        instance._direct_token = token
        instance._client = None
        return instance

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the HTTP client.

        Returns:
            Configured httpx.AsyncClient.
        """
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=GRAPH_API_BASE,
                timeout=30.0,
            )
        return self._client

    async def _get_headers(self) -> dict[str, str]:
        """Get request headers with auth token.

        Uses the direct token if available (frontend flow), otherwise
        falls back to the AuthService token cache (CLI flow).

        Returns:
            Headers dictionary with Authorization.
        """
        if self._direct_token:
            token = self._direct_token
        else:
            token = await self.auth.get_access_token()

        return {
            "Authorization": f"Bearer {token}",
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
        """Make an authenticated request to Graph API.

        Args:
            method: HTTP method (GET, POST, PATCH, DELETE).
            endpoint: API endpoint path (without base URL).
            params: Query parameters.
            json_data: JSON body data.

        Returns:
            Response JSON as dictionary.

        Raises:
            GraphClientError: If request fails.
        """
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

            if response.status_code == 204:  # No content
                return {}

            return response.json()  # type: ignore[no-any-return]

        except httpx.HTTPStatusError as e:
            error_body = e.response.text
            logger.error(
                "Graph API request failed",
                endpoint=endpoint,
                status_code=e.response.status_code,
                error=error_body,
            )
            raise GraphClientError(
                f"Graph API error: {error_body}",
                status_code=e.response.status_code,
            ) from e
        except httpx.RequestError as e:
            logger.error("Graph API request error", endpoint=endpoint, error=str(e))
            raise GraphClientError(f"Request failed: {e}") from e

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            logger.debug("Closed Graph client")

    async def __aenter__(self) -> "GraphClient":
        """Async context manager entry."""
        return self

    async def __aexit__(self, *args: object) -> None:
        """Async context manager exit."""
        await self.close()

    # =========================================================================
    # User Operations
    # =========================================================================

    async def get_me(self) -> dict[str, Any]:
        """Get current user profile.

        Returns:
            User profile dictionary.
        """
        return await self._request("GET", "/me")

    # =========================================================================
    # Message Operations
    # =========================================================================

    async def get_inbox_messages(
        self,
        *,
        limit: int = 50,
        skip: int = 0,
        filter_query: str | None = None,
        order_by: str = "receivedDateTime desc",
        include_body: bool = False,
        include_headers: bool = False,
    ) -> list[EmailMessage]:
        """Fetch messages from inbox.

        Args:
            limit: Maximum messages to return.
            skip: Number of messages to skip (pagination).
            filter_query: OData filter expression.
            order_by: Sort order.
            include_body: Include full message body.
            include_headers: Include internet message headers (for List-Unsubscribe, etc.).

        Returns:
            List of EmailMessage objects.
        """
        fields = list(DEFAULT_MESSAGE_FIELDS)
        if include_body:
            fields.append("body")
        if include_headers:
            fields.append("internetMessageHeaders")

        params: dict[str, Any] = {
            "$select": ",".join(fields),
            "$top": min(limit, 100),  # Graph API max is 100
            "$skip": skip,
            "$orderby": order_by,
        }

        if filter_query:
            params["$filter"] = filter_query

        result = await self._request("GET", "/me/mailFolders/inbox/messages", params=params)
        messages = result.get("value", [])

        logger.debug("Fetched inbox messages", count=len(messages))
        return [EmailMessage.from_graph(msg) for msg in messages]

    async def get_message(
        self,
        message_id: str,
        *,
        include_body: bool = True,
        include_headers: bool = False,
    ) -> EmailMessage:
        """Get a single message by ID.

        Args:
            message_id: Microsoft Graph message ID.
            include_body: Include full message body.
            include_headers: Include internet message headers.

        Returns:
            EmailMessage object.
        """
        fields = list(DEFAULT_MESSAGE_FIELDS)
        if include_body:
            fields.append("body")
        if include_headers:
            fields.append("internetMessageHeaders")

        params = {"$select": ",".join(fields)}
        result = await self._request("GET", f"/me/messages/{message_id}", params=params)

        return EmailMessage.from_graph(result)

    async def get_unread_messages(
        self,
        *,
        limit: int = 50,
        include_headers: bool = False,
    ) -> list[EmailMessage]:
        """Fetch unread messages from inbox.

        Args:
            limit: Maximum messages to return.
            include_headers: Include internet message headers.

        Returns:
            List of unread EmailMessage objects.
        """
        return await self.get_inbox_messages(
            limit=limit,
            filter_query="isRead eq false",
            include_headers=include_headers,
        )

    async def search_messages(
        self,
        query: str,
        *,
        limit: int = 25,
    ) -> list[EmailMessage]:
        """Search messages using KQL.

        Args:
            query: Search query string.
            limit: Maximum results.

        Returns:
            List of matching EmailMessage objects.
        """
        fields = list(DEFAULT_MESSAGE_FIELDS)
        params: dict[str, Any] = {
            "$select": ",".join(fields),
            "$top": min(limit, 100),
            "$search": f'"{query}"',
        }

        result = await self._request("GET", "/me/messages", params=params)
        messages = result.get("value", [])

        logger.debug("Search returned", count=len(messages), query=query)
        return [EmailMessage.from_graph(msg) for msg in messages]

    # =========================================================================
    # Message Updates
    # =========================================================================

    async def mark_as_read(
        self,
        message_id: str,
        *,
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

    async def set_categories(
        self,
        message_id: str,
        categories: list[str],
    ) -> None:
        """Set categories on a message.

        Args:
            message_id: Message ID to update.
            categories: List of category names to apply.
        """
        await self._request(
            "PATCH",
            f"/me/messages/{message_id}",
            json_data={"categories": categories},
        )
        logger.debug("Set categories", message_id=message_id, categories=categories)

    async def add_category(
        self,
        message_id: str,
        category: str,
    ) -> None:
        """Add a single category to a message.

        Args:
            message_id: Message ID to update.
            category: Category name to add.
        """
        # Get current categories first
        msg = await self.get_message(message_id, include_body=False)
        categories = list(msg.categories)
        if category not in categories:
            categories.append(category)
            await self.set_categories(message_id, categories)

    async def move_message(
        self,
        message_id: str,
        destination_folder_id: str,
    ) -> str:
        """Move a message to another folder.

        Args:
            message_id: Message ID to move.
            destination_folder_id: Target folder ID.

        Returns:
            New message ID after move.
        """
        result = await self._request(
            "POST",
            f"/me/messages/{message_id}/move",
            json_data={"destinationId": destination_folder_id},
        )
        new_id = str(result.get("id", message_id))
        logger.debug("Moved message", message_id=message_id, destination=destination_folder_id)
        return new_id

    async def delete_message(self, message_id: str) -> None:
        """Delete a message (move to Deleted Items).

        Args:
            message_id: Message ID to delete.
        """
        await self._request("DELETE", f"/me/messages/{message_id}")
        logger.debug("Deleted message", message_id=message_id)

    async def get_attachments(self, message_id: str) -> list[dict[str, Any]]:
        """Get attachments for a message.

        Args:
            message_id: Message ID to get attachments for.

        Returns:
            List of attachment dictionaries with id, name, contentType, size, isInline.
        """
        result = await self._request(
            "GET",
            f"/me/messages/{message_id}/attachments",
            params={"$select": "id,name,contentType,size,isInline"},
        )
        attachments = result.get("value", [])
        logger.debug("Fetched attachments", message_id=message_id, count=len(attachments))
        return attachments  # type: ignore[no-any-return]

    async def get_thread_messages(self, conversation_id: str) -> list["EmailMessage"]:
        """Get all messages in a conversation thread.

        Args:
            conversation_id: Conversation ID to get messages for.

        Returns:
            List of EmailMessage objects in the thread.
        """
        # Escape to prevent OData injection
        safe_conversation_id = escape_odata_string(conversation_id)
        result = await self._request(
            "GET",
            "/me/messages",
            params={
                "$filter": f"conversationId eq '{safe_conversation_id}'",
                "$select": ",".join(DEFAULT_MESSAGE_FIELDS),
                "$orderby": "receivedDateTime asc",
                "$top": 50,
            },
        )
        messages = result.get("value", [])
        logger.debug(
            "Fetched thread messages", conversation_id=conversation_id, count=len(messages)
        )
        return [EmailMessage.from_graph(msg) for msg in messages]

    # =========================================================================
    # Folder Operations
    # =========================================================================

    async def get_mail_folders(self) -> list[dict[str, Any]]:
        """Get all mail folders.

        Returns:
            List of folder dictionaries.
        """
        result = await self._request(
            "GET",
            "/me/mailFolders",
            params={"$top": 100, "includeHiddenFolders": "true"},
        )
        return result.get("value", [])  # type: ignore[no-any-return]

    async def get_folder_by_name(self, name: str) -> dict[str, Any] | None:
        """Find a folder by display name.

        Args:
            name: Folder display name to find.

        Returns:
            Folder dictionary or None if not found.
        """
        folders = await self.get_mail_folders()
        for folder in folders:
            if folder.get("displayName", "").lower() == name.lower():
                return folder
        return None

    async def create_mail_folder(
        self,
        display_name: str,
        *,
        parent_folder_id: str | None = None,
    ) -> dict[str, Any]:
        """Create a new mail folder.

        Args:
            display_name: Name for the new folder.
            parent_folder_id: Parent folder ID (None for root).

        Returns:
            Created folder dictionary.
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
        logger.info("Created mail folder", name=display_name)
        return result

    async def get_or_create_folder(self, display_name: str) -> dict[str, Any]:
        """Get existing folder or create new one.

        Args:
            display_name: Folder name.

        Returns:
            Folder dictionary (existing or newly created).
        """
        folder = await self.get_folder_by_name(display_name)
        if folder:
            return folder
        return await self.create_mail_folder(display_name)

    # =========================================================================
    # Microsoft 365 Groups
    # =========================================================================

    async def get_my_groups(
        self,
        *,
        limit: int = 100,
        include_hidden: bool = False,
    ) -> list["M365Group"]:
        """Fetch all M365 Groups user is a member of.

        Args:
            limit: Maximum number of groups to return.
            include_hidden: Include groups with hidden membership.

        Returns:
            List of M365Group instances.
        """
        from mysa_mail.models.group import M365Group

        # Get unified groups (Microsoft 365 Groups) only
        params: dict[str, Any] = {
            "$top": limit,
            "$select": "id,displayName,mail,mailNickname,description,visibility,"
            "groupTypes,mailEnabled,securityEnabled,createdDateTime,"
            "renewedDateTime,classification,theme",
            "$filter": "groupTypes/any(c:c eq 'Unified')",
            "$orderby": "displayName",
        }

        result = await self._request("GET", "/me/memberOf/microsoft.graph.group", params=params)
        groups_data = result.get("value", [])

        logger.debug("Fetched user groups", count=len(groups_data))
        return [M365Group.from_graph(g) for g in groups_data]

    async def get_group(
        self,
        group_id: str,
    ) -> "M365Group":
        """Get a specific group by ID.

        Args:
            group_id: Group ID to fetch.

        Returns:
            M365Group instance.
        """
        from mysa_mail.models.group import M365Group

        result = await self._request(
            "GET",
            f"/groups/{group_id}",
            params={
                "$select": "id,displayName,mail,mailNickname,description,visibility,"
                "groupTypes,mailEnabled,securityEnabled,createdDateTime,"
                "renewedDateTime,classification,theme",
            },
        )
        return M365Group.from_graph(result)

    async def get_group_conversations(
        self,
        group_id: str,
        *,
        limit: int = 25,
    ) -> list["GroupConversation"]:
        """Fetch conversations from a group mailbox.

        Args:
            group_id: Group ID to fetch conversations for.
            limit: Maximum number of conversations.

        Returns:
            List of GroupConversation instances.
        """
        from mysa_mail.models.group import GroupConversation

        params: dict[str, Any] = {
            "$top": limit,
            "$orderby": "lastDeliveredDateTime desc",
        }

        result = await self._request(
            "GET",
            f"/groups/{group_id}/conversations",
            params=params,
        )
        conversations = result.get("value", [])

        logger.debug(
            "Fetched group conversations",
            group_id=group_id,
            count=len(conversations),
        )
        return [GroupConversation.from_graph(c, group_id=group_id) for c in conversations]

    async def get_group_threads(
        self,
        group_id: str,
        conversation_id: str,
        *,
        limit: int = 25,
    ) -> list["GroupThread"]:
        """Get threads in a conversation.

        Args:
            group_id: Group ID.
            conversation_id: Conversation ID.
            limit: Maximum number of threads.

        Returns:
            List of GroupThread instances.
        """
        from mysa_mail.models.group import GroupThread

        params: dict[str, Any] = {
            "$top": limit,
            "$expand": "posts($select=id,from,body,receivedDateTime,hasAttachments)",
        }

        result = await self._request(
            "GET",
            f"/groups/{group_id}/conversations/{conversation_id}/threads",
            params=params,
        )
        threads = result.get("value", [])

        logger.debug(
            "Fetched group threads",
            group_id=group_id,
            conversation_id=conversation_id,
            count=len(threads),
        )
        return [
            GroupThread.from_graph(t, conversation_id=conversation_id, group_id=group_id)
            for t in threads
        ]

    async def get_group_posts(
        self,
        group_id: str,
        conversation_id: str,
        thread_id: str,
        *,
        limit: int = 50,
    ) -> list["GroupPost"]:
        """Get posts in a thread.

        Args:
            group_id: Group ID.
            conversation_id: Conversation ID.
            thread_id: Thread ID.
            limit: Maximum number of posts.

        Returns:
            List of GroupPost instances.
        """
        from mysa_mail.models.group import GroupPost

        result = await self._request(
            "GET",
            f"/groups/{group_id}/conversations/{conversation_id}/threads/{thread_id}/posts",
            params={"$top": limit},
        )
        posts = result.get("value", [])

        return [
            GroupPost.from_graph(
                p,
                conversation_id=conversation_id,
                thread_id=thread_id,
                group_id=group_id,
            )
            for p in posts
        ]

    async def search_group(
        self,
        group_id: str,
        query: str,
        *,
        limit: int = 25,
    ) -> list["GroupConversation"]:
        """Search within a group's conversations.

        Args:
            group_id: Group ID to search.
            query: Search query.
            limit: Maximum results.

        Returns:
            List of matching conversations.
        """
        from mysa_mail.models.group import GroupConversation

        # Filter conversations by topic containing query
        # Escape user input to prevent OData injection
        params: dict[str, Any] = {
            "$top": limit,
            "$filter": f"contains(topic, '{escape_odata_string(query)}')",
            "$orderby": "lastDeliveredDateTime desc",
        }

        try:
            result = await self._request(
                "GET",
                f"/groups/{group_id}/conversations",
                params=params,
            )
            conversations = result.get("value", [])
        except GraphClientError:
            # Fall back to fetching all and filtering client-side
            all_convos = await self.get_group_conversations(group_id, limit=100)
            query_lower = query.lower()
            conversations = [
                c
                for c in all_convos
                if query_lower in c.topic.lower() or query_lower in c.preview.lower()
            ][:limit]
            return conversations  # type: ignore[return-value]

        return [GroupConversation.from_graph(c, group_id=group_id) for c in conversations]

    async def search_all(
        self,
        query: str,
        *,
        inbox_limit: int = 25,
        group_limit: int = 10,
        include_groups: list[str] | None = None,
    ) -> "SearchResult":
        """Search across inbox and all group mailboxes.

        Args:
            query: Search query.
            inbox_limit: Maximum inbox results.
            group_limit: Maximum results per group.
            include_groups: Specific group IDs to search (None for all).

        Returns:
            SearchResult with combined results.
        """
        import time

        from mysa_mail.models.group import SearchResult

        start_time = time.time()

        # Search inbox
        inbox_messages = await self.search_messages(query, limit=inbox_limit)
        inbox_results = [
            {
                "id": msg.id,
                "subject": msg.subject,
                "sender": msg.from_address.email if msg.from_address else None,
                "received": msg.received_at.isoformat(),
                "source": "inbox",
            }
            for msg in inbox_messages
        ]

        # Get groups to search
        if include_groups is None:
            groups = await self.get_my_groups(limit=20)
            group_ids = [g.id for g in groups if g.mail_enabled]
        else:
            group_ids = include_groups

        # Search each group
        group_results: dict[str, list[dict[str, object]]] = {}
        for group_id in group_ids:
            try:
                convos = await self.search_group(group_id, query, limit=group_limit)
                if convos:
                    group_results[group_id] = [
                        {
                            "id": c.id,
                            "topic": c.topic,
                            "preview": c.preview,
                            "last_delivered": c.last_delivered_at.isoformat(),
                            "senders": c.unique_senders,
                            "source": "group",
                            "group_id": group_id,
                        }
                        for c in convos
                    ]
            except GraphClientError as e:
                logger.warning(
                    "Failed to search group",
                    group_id=group_id,
                    error=str(e),
                )
                continue

        duration_ms = (time.time() - start_time) * 1000
        total_results = len(inbox_results) + sum(len(r) for r in group_results.values())

        logger.info(
            "Unified search completed",
            query=query,
            total_results=total_results,
            duration_ms=duration_ms,
        )

        return SearchResult(
            query=query,
            total_results=total_results,
            inbox_results=inbox_results,
            group_results=group_results,
            searched_groups=group_ids,
            search_duration_ms=duration_ms,
        )

    async def get_group_subscription_status(self, group_id: str) -> bool:
        """Check if user is subscribed to group emails.

        Args:
            group_id: Group ID to check.

        Returns:
            True if subscribed to receive group emails.
        """
        try:
            result = await self._request(
                "GET",
                f"/groups/{group_id}/members/$ref",
            )
            # If we can access members, check subscription
            # This is a simplified check - actual subscription status
            # requires checking user's notification settings
            return True
        except GraphClientError:
            return False


# Type hints for forward references
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mysa_mail.models.group import (
        GroupConversation,
        GroupPost,
        GroupThread,
        M365Group,
        SearchResult,
    )


@lru_cache
def get_graph_client() -> GraphClient:
    """Get cached Graph client instance.

    Returns:
        Singleton GraphClient instance.
    """
    return GraphClient()
