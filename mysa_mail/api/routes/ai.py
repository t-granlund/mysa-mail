"""AI-powered features API endpoints.

Provides endpoints for:
- Smart reply suggestions
- Email summarization
- Action item extraction
- Thread analysis
"""

from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from mysa_mail.ai.reply_service import (
    AIReplyService,
    ReplyContext,
    ReplyTone,
    get_ai_reply_service,
)
from mysa_mail.ai.summarize import (
    summarize_email,
    summarize_thread,
    extract_action_items,
)
from mysa_mail.api.deps import GraphDep
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/ai")


# =============================================================================
# Request/Response Models
# =============================================================================


class GenerateRepliesRequest(BaseModel):
    """Request to generate reply suggestions."""

    message_id: str = Field(..., description="ID of the message to reply to")
    user_name: str = Field("User", description="User's name for signature")
    user_title: str | None = Field(None, description="User's title")
    preferred_tone: str = Field("professional", description="Preferred tone")
    num_suggestions: int = Field(3, ge=1, le=5)
    include_thread_context: bool = Field(True, description="Include thread history")


class ReplySuggestionResponse(BaseModel):
    """A single reply suggestion."""

    id: str
    content: str
    tone: str
    length: str
    confidence: float
    includes_action_items: bool = False
    includes_meeting_response: bool = False


class GenerateRepliesResponse(BaseModel):
    """Response with reply suggestions."""

    message_id: str
    suggestions: list[ReplySuggestionResponse]


class SummarizeRequest(BaseModel):
    """Request to summarize content."""

    message_id: str | None = Field(None, description="Single message ID")
    conversation_id: str | None = Field(None, description="Conversation/thread ID")


class SummaryResponse(BaseModel):
    """Summary response."""

    summary: str
    key_points: list[str] = Field(default_factory=list)
    action_items: list[str] = Field(default_factory=list)
    sentiment: str = "neutral"
    urgency: str = "medium"
    topics: list[str] = Field(default_factory=list)


class ThreadSummaryResponse(BaseModel):
    """Thread summary response."""

    summary: str
    participants: list[str] = Field(default_factory=list)
    key_decisions: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    action_items: list[str] = Field(default_factory=list)
    timeline: list[dict[str, str]] = Field(default_factory=list)
    status: str = "pending"


class ActionItemResponse(BaseModel):
    """An extracted action item."""

    description: str
    owner: str | None = None
    due_date: str | None = None
    priority: str = "medium"


# =============================================================================
# Endpoints
# =============================================================================


@router.get("/status")
async def get_ai_status() -> dict[str, dict[str, bool]]:
    """Return lightweight AI availability status for the frontend."""
    return {"status": {"available": True, "blockedByGPC": False}}


@router.post("/replies", response_model=GenerateRepliesResponse)
async def generate_replies(
    request: GenerateRepliesRequest,
    graph: GraphDep,
) -> GenerateRepliesResponse:
    """
    Generate smart reply suggestions for an email.

    Uses AI to analyze the email and generate contextual,
    tone-appropriate reply options.
    """
    try:
        # Fetch the message
        message = await graph.get_message(
            request.message_id,
            include_body=True,
            include_headers=True,
        )

        # Optionally fetch thread context
        thread_messages = []
        if request.include_thread_context and message.conversation_id:
            try:
                thread_messages = await graph.get_thread_messages(message.conversation_id)
            except Exception as e:
                logger.warning("Failed to fetch thread context", error=str(e))

        # Build context
        try:
            tone = ReplyTone(request.preferred_tone)
        except ValueError:
            tone = ReplyTone.PROFESSIONAL

        context = ReplyContext(
            email=message,
            thread_messages=thread_messages,
            user_name=request.user_name,
            user_title=request.user_title,
            preferred_tone=tone,
        )

        # Generate replies
        service = get_ai_reply_service()
        suggestions = await service.generate_replies(
            context,
            num_suggestions=request.num_suggestions,
        )

        return GenerateRepliesResponse(
            message_id=request.message_id,
            suggestions=[
                ReplySuggestionResponse(
                    id=s.id,
                    content=s.content,
                    tone=s.tone.value,
                    length=s.length,
                    confidence=s.confidence,
                    includes_action_items=s.includes_action_items,
                    includes_meeting_response=s.includes_meeting_response,
                )
                for s in suggestions
            ],
        )

    except Exception as e:
        logger.error("Failed to generate replies", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate replies: {e}",
        )


@router.get("/summarize/{message_id}", response_model=SummaryResponse)
async def summarize_message(
    message_id: str,
    graph: GraphDep,
) -> SummaryResponse:
    """
    Generate a summary of a single email.
    """
    try:
        message = await graph.get_message(message_id, include_body=True)
        summary = await summarize_email(message)

        return SummaryResponse(
            summary=summary.summary,
            key_points=summary.key_points,
            action_items=summary.action_items,
            sentiment=summary.sentiment,
            urgency=summary.urgency,
            topics=summary.topics,
        )

    except Exception as e:
        logger.error("Failed to summarize message", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to summarize message: {e}",
        )


@router.get("/summarize/thread/{conversation_id}", response_model=ThreadSummaryResponse)
async def summarize_conversation(
    conversation_id: str,
    graph: GraphDep,
) -> ThreadSummaryResponse:
    """
    Generate a summary of an email thread.
    """
    try:
        messages = await graph.get_thread_messages(conversation_id)
        summary = await summarize_thread(messages)

        return ThreadSummaryResponse(
            summary=summary.summary,
            participants=summary.participants,
            key_decisions=summary.key_decisions,
            open_questions=summary.open_questions,
            action_items=summary.action_items,
            timeline=summary.timeline,
            status=summary.status,
        )

    except Exception as e:
        logger.error("Failed to summarize thread", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to summarize thread: {e}",
        )


@router.get("/actions/{message_id}", response_model=list[ActionItemResponse])
async def get_action_items(
    message_id: str,
    graph: GraphDep,
) -> list[ActionItemResponse]:
    """
    Extract action items from an email.
    """
    try:
        message = await graph.get_message(message_id, include_body=True)
        items = await extract_action_items(message)

        return [
            ActionItemResponse(
                description=item.get("description", ""),
                owner=item.get("owner"),
                due_date=item.get("due_date"),
                priority=item.get("priority", "medium"),
            )
            for item in items
        ]

    except Exception as e:
        logger.error("Failed to extract action items", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to extract action items: {e}",
        )


@router.get("/analyze/{message_id}")
async def analyze_message(
    message_id: str,
    graph: GraphDep,
) -> dict[str, Any]:
    """
    Get comprehensive AI analysis of an email.

    Combines summary, action items, and metadata.
    """
    try:
        message = await graph.get_message(message_id, include_body=True)

        # Run analyses in parallel
        import asyncio

        summary_task = summarize_email(message)
        actions_task = extract_action_items(message)

        summary, actions = await asyncio.gather(summary_task, actions_task)

        return {
            "message_id": message_id,
            "subject": message.subject,
            "from": message.from_address.email if message.from_address else None,
            "summary": summary.to_dict(),
            "action_items": actions,
            "requires_response": len(actions) > 0 or summary.urgency == "high",
        }

    except Exception as e:
        logger.error("Failed to analyze message", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze message: {e}",
        )
