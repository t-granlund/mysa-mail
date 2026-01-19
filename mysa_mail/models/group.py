"""Microsoft 365 Groups models.

This module defines models for M365 Groups, including group metadata,
conversations, threads, and posts. These enable Mysa Mail to process
group mailboxes alongside personal inbox.

Example:
    >>> from mysa_mail.models.group import M365Group, GroupConversation
    >>> group = M365Group(
    ...     id="group-id",
    ...     display_name="Marketing Team",
    ...     mail="marketing@contoso.com",
    ... )
"""

from datetime import UTC, datetime
from enum import StrEnum, auto
from typing import Self

from pydantic import BaseModel, ConfigDict, Field


class GroupVisibility(StrEnum):
    """Visibility setting for M365 Groups."""

    PUBLIC = "public"
    PRIVATE = "private"
    HIDDEN_MEMBERSHIP = "hiddenmembership"


class GroupType(StrEnum):
    """Type of M365 Group."""

    UNIFIED = "unified"  # Microsoft 365 Group
    DYNAMIC_MEMBERSHIP = "dynamicmembership"
    SECURITY = "security"
    MAIL_ENABLED_SECURITY = "mailenabledsecurity"
    DISTRIBUTION = "distribution"


class M365Group(BaseModel):
    """Microsoft 365 Group model.

    Represents a unified group with associated mailbox, calendar,
    SharePoint site, and other resources.

    Attributes:
        id: Unique group identifier.
        display_name: Human-readable group name.
        mail: Group email address.
        mail_nickname: Short mail alias.
        description: Group description.
        visibility: Public/private visibility.
        group_types: List of group type flags.
        mail_enabled: Whether group has a mailbox.
        security_enabled: Whether group is security-enabled.
        created_at: When group was created.
        renewed_at: When group was last renewed.
        member_count: Approximate member count.
        is_subscribed: Whether user receives group emails.
    """

    model_config = ConfigDict(frozen=True)

    # Identity
    id: str = Field(..., description="Group ID")
    display_name: str = Field(..., description="Display name")
    mail: str | None = Field(default=None, description="Group email address")
    mail_nickname: str | None = Field(default=None, description="Mail alias")
    description: str | None = Field(default=None, description="Description")

    # Configuration
    visibility: GroupVisibility | None = Field(
        default=None,
        description="Visibility setting",
    )
    group_types: list[str] = Field(
        default_factory=list,
        description="Group type flags",
    )
    mail_enabled: bool = Field(default=True, description="Has mailbox")
    security_enabled: bool = Field(default=False, description="Security group")

    # Timestamps
    created_at: datetime | None = Field(default=None, description="Creation time")
    renewed_at: datetime | None = Field(default=None, description="Last renewal")

    # Membership
    member_count: int | None = Field(default=None, description="Member count")
    is_subscribed: bool = Field(
        default=True,
        description="User receives group emails",
    )

    # Classification
    classification: str | None = Field(
        default=None,
        description="Data classification label",
    )
    theme: str | None = Field(default=None, description="Group theme")

    @property
    def is_unified_group(self) -> bool:
        """Check if this is a Microsoft 365 unified group."""
        return "Unified" in self.group_types

    @property
    def is_team(self) -> bool:
        """Check if this group has an associated Team."""
        # Groups with Teams have specific resource provisioning
        return self.is_unified_group and self.mail_enabled

    @classmethod
    def from_graph(cls, data: dict[str, object]) -> Self:
        """Create from Microsoft Graph API response.

        Args:
            data: Graph API group object.

        Returns:
            M365Group instance.
        """
        # Parse timestamps
        created_str = data.get("createdDateTime")
        created_at = (
            datetime.fromisoformat(str(created_str).replace("Z", "+00:00"))
            if created_str
            else None
        )

        renewed_str = data.get("renewedDateTime")
        renewed_at = (
            datetime.fromisoformat(str(renewed_str).replace("Z", "+00:00"))
            if renewed_str
            else None
        )

        # Parse visibility
        visibility_str = data.get("visibility", "")
        try:
            visibility = GroupVisibility(str(visibility_str).lower()) if visibility_str else None
        except ValueError:
            visibility = None

        return cls(
            id=str(data.get("id", "")),
            display_name=str(data.get("displayName", "")),
            mail=data.get("mail"),  # type: ignore[arg-type]
            mail_nickname=data.get("mailNickname"),  # type: ignore[arg-type]
            description=data.get("description"),  # type: ignore[arg-type]
            visibility=visibility,
            group_types=list(data.get("groupTypes", [])),  # type: ignore[arg-type]
            mail_enabled=bool(data.get("mailEnabled", True)),
            security_enabled=bool(data.get("securityEnabled", False)),
            created_at=created_at,
            renewed_at=renewed_at,
            classification=data.get("classification"),  # type: ignore[arg-type]
            theme=data.get("theme"),  # type: ignore[arg-type]
        )


class GroupConversation(BaseModel):
    """Group conversation model.

    Represents a conversation thread in a group mailbox.

    Attributes:
        id: Conversation ID.
        topic: Conversation topic/subject.
        preview: Preview of latest message.
        has_attachments: Whether any message has attachments.
        last_delivered_at: When last message was delivered.
        unique_senders: List of unique sender emails.
        is_locked: Whether conversation is locked.
        group_id: Parent group ID.
    """

    model_config = ConfigDict(frozen=True)

    # Identity
    id: str = Field(..., description="Conversation ID")
    topic: str = Field(default="", description="Conversation topic")
    preview: str = Field(default="", description="Latest message preview")

    # Metadata
    has_attachments: bool = Field(default=False, description="Has attachments")
    last_delivered_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Last message time",
    )
    unique_senders: list[str] = Field(
        default_factory=list,
        description="Unique sender emails",
    )
    is_locked: bool = Field(default=False, description="Conversation locked")

    # Reference
    group_id: str | None = Field(default=None, description="Parent group ID")

    @property
    def sender_count(self) -> int:
        """Number of unique senders."""
        return len(self.unique_senders)

    @property
    def age_hours(self) -> float:
        """Hours since last message."""
        delta = datetime.now(UTC) - self.last_delivered_at.replace(tzinfo=UTC)
        return delta.total_seconds() / 3600

    @classmethod
    def from_graph(cls, data: dict[str, object], group_id: str | None = None) -> Self:
        """Create from Microsoft Graph API response.

        Args:
            data: Graph API conversation object.
            group_id: Optional parent group ID.

        Returns:
            GroupConversation instance.
        """
        # Parse timestamp
        delivered_str = data.get("lastDeliveredDateTime")
        last_delivered_at = (
            datetime.fromisoformat(str(delivered_str).replace("Z", "+00:00"))
            if delivered_str
            else datetime.now(UTC)
        )

        # Parse unique senders
        senders_data = data.get("uniqueSenders", [])
        unique_senders = [str(s) for s in senders_data] if isinstance(senders_data, list) else []

        return cls(
            id=str(data.get("id", "")),
            topic=str(data.get("topic", "")),
            preview=str(data.get("preview", "")),
            has_attachments=bool(data.get("hasAttachments", False)),
            last_delivered_at=last_delivered_at,
            unique_senders=unique_senders,
            is_locked=bool(data.get("isLocked", False)),
            group_id=group_id,
        )


class GroupThread(BaseModel):
    """Group conversation thread model.

    Represents a thread within a conversation.

    Attributes:
        id: Thread ID.
        topic: Thread topic.
        preview: Preview of first post.
        has_attachments: Whether any post has attachments.
        last_delivered_at: When last post was delivered.
        is_locked: Whether thread is locked.
        conversation_id: Parent conversation ID.
        group_id: Parent group ID.
        posts: List of posts in thread.
    """

    model_config = ConfigDict(frozen=True)

    # Identity
    id: str = Field(..., description="Thread ID")
    topic: str = Field(default="", description="Thread topic")
    preview: str = Field(default="", description="First post preview")

    # Metadata
    has_attachments: bool = Field(default=False, description="Has attachments")
    last_delivered_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Last post time",
    )
    is_locked: bool = Field(default=False, description="Thread locked")

    # References
    conversation_id: str | None = Field(default=None, description="Parent conversation")
    group_id: str | None = Field(default=None, description="Parent group")

    # Posts (lazy loaded)
    posts: list["GroupPost"] = Field(default_factory=list, description="Thread posts")

    @property
    def post_count(self) -> int:
        """Number of posts in thread."""
        return len(self.posts)

    @classmethod
    def from_graph(
        cls,
        data: dict[str, object],
        conversation_id: str | None = None,
        group_id: str | None = None,
    ) -> Self:
        """Create from Microsoft Graph API response."""
        delivered_str = data.get("lastDeliveredDateTime")
        last_delivered_at = (
            datetime.fromisoformat(str(delivered_str).replace("Z", "+00:00"))
            if delivered_str
            else datetime.now(UTC)
        )

        # Parse posts if present
        posts_data = data.get("posts", [])
        posts = [
            GroupPost.from_graph(p, group_id=group_id)
            for p in posts_data  # type: ignore[union-attr]
            if isinstance(p, dict)
        ]

        return cls(
            id=str(data.get("id", "")),
            topic=str(data.get("topic", "")),
            preview=str(data.get("preview", "")),
            has_attachments=bool(data.get("hasAttachments", False)),
            last_delivered_at=last_delivered_at,
            is_locked=bool(data.get("isLocked", False)),
            conversation_id=conversation_id,
            group_id=group_id,
            posts=posts,
        )


class GroupPost(BaseModel):
    """Group post model.

    Represents a single post/message within a thread.

    Attributes:
        id: Post ID.
        sender_name: Sender display name.
        sender_email: Sender email address.
        body_preview: Preview of post body.
        body_content: Full body content.
        body_type: Content type (text/html).
        has_attachments: Whether post has attachments.
        received_at: When post was received.
        conversation_id: Parent conversation ID.
        thread_id: Parent thread ID.
        group_id: Parent group ID.
    """

    model_config = ConfigDict(frozen=True)

    # Identity
    id: str = Field(..., description="Post ID")

    # Sender
    sender_name: str | None = Field(default=None, description="Sender name")
    sender_email: str | None = Field(default=None, description="Sender email")

    # Content
    body_preview: str = Field(default="", description="Body preview")
    body_content: str | None = Field(default=None, description="Full body")
    body_type: str = Field(default="text", description="Content type")

    # Metadata
    has_attachments: bool = Field(default=False, description="Has attachments")
    received_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Received time",
    )
    categories: list[str] = Field(default_factory=list, description="Categories")

    # References
    conversation_id: str | None = Field(default=None, description="Parent conversation")
    thread_id: str | None = Field(default=None, description="Parent thread")
    group_id: str | None = Field(default=None, description="Parent group")
    in_reply_to_id: str | None = Field(default=None, description="Reply to post ID")

    @classmethod
    def from_graph(
        cls,
        data: dict[str, object],
        conversation_id: str | None = None,
        thread_id: str | None = None,
        group_id: str | None = None,
    ) -> Self:
        """Create from Microsoft Graph API response."""
        # Parse sender
        sender_data = data.get("from", {})
        if isinstance(sender_data, dict):
            email_addr = sender_data.get("emailAddress", {})
            if isinstance(email_addr, dict):
                sender_name = email_addr.get("name")
                sender_email = email_addr.get("address")
            else:
                sender_name = None
                sender_email = None
        else:
            sender_name = None
            sender_email = None

        # Parse body
        body_data = data.get("body", {})
        if isinstance(body_data, dict):
            body_content = body_data.get("content")
            body_type = body_data.get("contentType", "text")
        else:
            body_content = None
            body_type = "text"

        # Parse timestamp
        received_str = data.get("receivedDateTime")
        received_at = (
            datetime.fromisoformat(str(received_str).replace("Z", "+00:00"))
            if received_str
            else datetime.now(UTC)
        )

        return cls(
            id=str(data.get("id", "")),
            sender_name=sender_name,  # type: ignore[arg-type]
            sender_email=sender_email,  # type: ignore[arg-type]
            body_preview=str(body_content or "")[:255] if body_content else "",
            body_content=body_content,  # type: ignore[arg-type]
            body_type=str(body_type),
            has_attachments=bool(data.get("hasAttachments", False)),
            received_at=received_at,
            categories=list(data.get("categories", [])),  # type: ignore[arg-type]
            conversation_id=conversation_id,
            thread_id=thread_id,
            group_id=group_id,
            in_reply_to_id=data.get("inReplyTo", {}).get("id") if isinstance(data.get("inReplyTo"), dict) else None,  # type: ignore[arg-type]
        )


class SearchResult(BaseModel):
    """Unified search result across inbox and groups.

    Attributes:
        query: Original search query.
        total_results: Total matches found.
        inbox_results: Results from personal inbox.
        group_results: Results from group mailboxes.
        searched_groups: Groups that were searched.
    """

    model_config = ConfigDict(frozen=True)

    query: str = Field(..., description="Search query")
    total_results: int = Field(default=0, description="Total matches")

    # Personal inbox
    inbox_results: list[dict[str, object]] = Field(
        default_factory=list,
        description="Inbox message results",
    )

    # Groups
    group_results: dict[str, list[dict[str, object]]] = Field(
        default_factory=dict,
        description="Results by group ID",
    )
    searched_groups: list[str] = Field(
        default_factory=list,
        description="Group IDs that were searched",
    )

    # Timing
    search_duration_ms: float = Field(default=0.0, description="Search duration")

    @property
    def inbox_count(self) -> int:
        """Count of inbox results."""
        return len(self.inbox_results)

    @property
    def group_count(self) -> int:
        """Count of group results."""
        return sum(len(results) for results in self.group_results.values())
