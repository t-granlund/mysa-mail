"""Microsoft 365 Groups API routes.

This module provides REST endpoints for accessing M365 Group mailboxes,
conversations, and unified search across inbox and groups.

Endpoints:
    GET /groups - List user's M365 Groups
    GET /groups/{id} - Get a specific group
    GET /groups/{id}/conversations - Get group conversations
    GET /groups/{id}/conversations/{conv_id}/threads - Get conversation threads
    GET /groups/{id}/search - Search within a group
    GET /groups/search-all - Search across inbox and all groups
"""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from mysa_mail.api.deps import GraphDep
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/groups", tags=["Groups"])


# =============================================================================
# Response Models
# =============================================================================


class GroupResponse(BaseModel):
    """Response model for a single group."""

    id: str
    display_name: str
    mail: str | None = None
    mail_nickname: str | None = None
    description: str | None = None
    visibility: str | None = None
    is_unified_group: bool = True
    mail_enabled: bool = True
    member_count: int | None = None
    created_at: datetime | None = None


class GroupListResponse(BaseModel):
    """Response model for list of groups."""

    groups: list[GroupResponse]
    count: int


class ConversationResponse(BaseModel):
    """Response model for a group conversation."""

    id: str
    topic: str
    preview: str = ""
    has_attachments: bool = False
    last_delivered_at: datetime
    unique_senders: list[str] = Field(default_factory=list)
    sender_count: int = 0
    age_hours: float = 0.0
    group_id: str


class ConversationListResponse(BaseModel):
    """Response model for list of conversations."""

    group_id: str
    group_name: str | None = None
    conversations: list[ConversationResponse]
    count: int


class ThreadResponse(BaseModel):
    """Response model for a conversation thread."""

    id: str
    topic: str
    preview: str = ""
    has_attachments: bool = False
    last_delivered_at: datetime
    post_count: int = 0
    is_locked: bool = False


class ThreadListResponse(BaseModel):
    """Response model for list of threads."""

    group_id: str
    conversation_id: str
    threads: list[ThreadResponse]
    count: int


class PostResponse(BaseModel):
    """Response model for a thread post."""

    id: str
    sender_name: str | None = None
    sender_email: str | None = None
    body_preview: str = ""
    received_at: datetime
    has_attachments: bool = False


class UnifiedSearchResultResponse(BaseModel):
    """Response model for unified search across inbox and groups."""

    query: str
    total_results: int
    inbox_count: int
    group_count: int
    inbox_results: list[dict[str, Any]]
    group_results: dict[str, list[dict[str, Any]]]
    searched_groups: list[str]
    search_duration_ms: float


# =============================================================================
# Endpoints
# =============================================================================


@router.get("", response_model=GroupListResponse)
async def list_groups(
    graph: GraphDep,
    limit: int = Query(default=50, ge=1, le=100, description="Maximum groups to return"),
) -> GroupListResponse:
    """List all M365 Groups the user is a member of.

    Returns unified groups (Microsoft 365 Groups) with mail-enabled mailboxes.
    """
    try:
        groups = await graph.get_my_groups(limit=limit)

        return GroupListResponse(
            groups=[
                GroupResponse(
                    id=g.id,
                    display_name=g.display_name,
                    mail=g.mail,
                    mail_nickname=g.mail_nickname,
                    description=g.description,
                    visibility=g.visibility.value if g.visibility else None,
                    is_unified_group=g.is_unified_group,
                    mail_enabled=g.mail_enabled,
                    member_count=g.member_count,
                    created_at=g.created_at,
                )
                for g in groups
            ],
            count=len(groups),
        )

    except Exception as e:
        logger.error("Failed to list groups", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch groups. Please try again.",
        ) from e


# NOTE: /search-all MUST come before /{group_id} to avoid route shadowing!
@router.get("/search-all", response_model=UnifiedSearchResultResponse)
async def search_all(
    graph: GraphDep,
    q: str = Query(..., min_length=2, description="Search query"),
    inbox_limit: int = Query(default=25, ge=1, le=100, description="Max inbox results"),
    group_limit: int = Query(default=10, ge=1, le=50, description="Max results per group"),
) -> UnifiedSearchResultResponse:
    """Search across inbox and all M365 Groups.

    Performs a unified search across the user's personal inbox and
    all group mailboxes they have access to.
    """
    try:
        result = await graph.search_all(
            query=q,
            inbox_limit=inbox_limit,
            group_limit=group_limit,
        )

        return UnifiedSearchResultResponse(
            query=result.query,
            total_results=result.total_results,
            inbox_count=result.inbox_count,
            group_count=result.group_count,
            inbox_results=result.inbox_results,
            group_results=result.group_results,
            searched_groups=result.searched_groups,
            search_duration_ms=result.search_duration_ms,
        )

    except Exception as e:
        # Log full error details server-side only
        logger.error("Unified search failed", query=q, error=str(e))
        # Return generic message to client - don't expose exception details
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Search failed. Please try again later.",
        ) from e


@router.get("/{group_id}", response_model=GroupResponse)
async def get_group(
    group_id: str,
    graph: GraphDep,
) -> GroupResponse:
    """Get a specific group by ID."""
    try:
        group = await graph.get_group(group_id)

        return GroupResponse(
            id=group.id,
            display_name=group.display_name,
            mail=group.mail,
            mail_nickname=group.mail_nickname,
            description=group.description,
            visibility=group.visibility.value if group.visibility else None,
            is_unified_group=group.is_unified_group,
            mail_enabled=group.mail_enabled,
            member_count=group.member_count,
            created_at=group.created_at,
        )

    except Exception as e:
        logger.error("Failed to get group", group_id=group_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group not found: {group_id}",
        )


@router.get("/{group_id}/conversations", response_model=ConversationListResponse)
async def get_group_conversations(
    group_id: str,
    graph: GraphDep,
    limit: int = Query(default=25, ge=1, le=100, description="Maximum conversations"),
) -> ConversationListResponse:
    """Get conversations from a group mailbox.

    Returns recent conversations sorted by last activity.
    """
    try:
        # Get group info first
        group = await graph.get_group(group_id)

        # Get conversations
        conversations = await graph.get_group_conversations(group_id, limit=limit)

        return ConversationListResponse(
            group_id=group_id,
            group_name=group.display_name,
            conversations=[
                ConversationResponse(
                    id=c.id,
                    topic=c.topic,
                    preview=c.preview,
                    has_attachments=c.has_attachments,
                    last_delivered_at=c.last_delivered_at,
                    unique_senders=c.unique_senders,
                    sender_count=c.sender_count,
                    age_hours=c.age_hours,
                    group_id=group_id,
                )
                for c in conversations
            ],
            count=len(conversations),
        )

    except Exception as e:
        logger.error(
            "Failed to get group conversations",
            group_id=group_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch conversations. Please try again.",
        ) from e


@router.get(
    "/{group_id}/conversations/{conversation_id}/threads",
    response_model=ThreadListResponse,
)
async def get_conversation_threads(
    group_id: str,
    conversation_id: str,
    graph: GraphDep,
    limit: int = Query(default=25, ge=1, le=50, description="Maximum threads"),
) -> ThreadListResponse:
    """Get threads in a conversation.

    Returns threads with post counts.
    """
    try:
        threads = await graph.get_group_threads(group_id, conversation_id, limit=limit)

        return ThreadListResponse(
            group_id=group_id,
            conversation_id=conversation_id,
            threads=[
                ThreadResponse(
                    id=t.id,
                    topic=t.topic,
                    preview=t.preview,
                    has_attachments=t.has_attachments,
                    last_delivered_at=t.last_delivered_at,
                    post_count=t.post_count,
                    is_locked=t.is_locked,
                )
                for t in threads
            ],
            count=len(threads),
        )

    except Exception as e:
        # Log full error details server-side only
        logger.error(
            "Failed to get threads",
            group_id=group_id,
            conversation_id=conversation_id,
            error=str(e),
        )
        # Return generic message to client - don't expose exception details
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch threads. Please try again later.",
        ) from e


@router.get("/{group_id}/search", response_model=ConversationListResponse)
async def search_group(
    group_id: str,
    graph: GraphDep,
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(default=25, ge=1, le=100, description="Maximum results"),
) -> ConversationListResponse:
    """Search within a group's conversations.

    Searches conversation topics and content.
    """
    try:
        # Get group info
        group = await graph.get_group(group_id)

        # Search
        conversations = await graph.search_group(group_id, q, limit=limit)

        return ConversationListResponse(
            group_id=group_id,
            group_name=group.display_name,
            conversations=[
                ConversationResponse(
                    id=c.id,
                    topic=c.topic,
                    preview=c.preview,
                    has_attachments=c.has_attachments,
                    last_delivered_at=c.last_delivered_at,
                    unique_senders=c.unique_senders,
                    sender_count=c.sender_count,
                    age_hours=c.age_hours,
                    group_id=group_id,
                )
                for c in conversations
            ],
            count=len(conversations),
        )

    except Exception as e:
        # Log full error details server-side only
        logger.error(
            "Failed to search group",
            group_id=group_id,
            query=q,
            error=str(e),
        )
        # Return generic message to client - don't expose exception details
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Search failed. Please try again later.",
        ) from e
