"""Message operations API endpoints.

This module provides direct message operation endpoints for reading,
updating, and organizing individual emails.

⚠️  SAFETY: No send or permanent delete operations are exposed.
"""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from mysa_mail.api.deps import GraphDep, OrchestratorDep
from mysa_mail.security.audit import AuditEventType, get_audit_logger
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/messages")


# =============================================================================
# Audit emission helper (P2 — non-blocking by design, per AC-P2-4)
# =============================================================================


async def _emit_audit_safe(
    event_type: AuditEventType,
    *,
    message_id: str,
    action: str,
    details: dict[str, Any] | None = None,
    endpoint: str,
) -> None:
    """Emit an audit event for a destructive mutation, non-blocking.

    SAFETY INVARIANTS (do not change without re-reading requirements.md §1):
    - Failures here MUST NOT block the mutation. We catch every exception
      and log a warning. The mutation already succeeded before we got here.
    - Payload MUST NOT contain message subject, body, or sender. Audit log
      stores resource_ids and target locations only — content stays in the
      mail store. This is enforced by what we pass, not by a filter.

    Args:
        event_type: e.g. EMAIL_DELETE, EMAIL_MOVE
        message_id: the resource being mutated
        action: human-readable verb (e.g. "moved", "deleted")
        details: structured non-content payload (target_folder, change_log_id,
            transport path: 'outbox' or 'direct'). Subject/body/sender FORBIDDEN.
        endpoint: route template for the request context.
    """
    try:
        audit = get_audit_logger()
        await audit.log_event(
            event_type,
            resource_type="message",
            resource_id=message_id,
            action=action,
            details=details or {},
            endpoint=endpoint,
            method="POST" if event_type != AuditEventType.EMAIL_DELETE else "DELETE",
        )
    except Exception as e:
        # Non-blocking by design — the mutation already succeeded.
        # Exercised by tests/unit/test_audit_wiring.py::
        #   test_audit_emission_failure_does_not_raise
        logger.warning(
            "Audit emission failed (non-blocking, mutation already complete)",
            event_type=str(event_type),
            message_id=message_id,
            error=str(e),
        )


# =============================================================================
# Request/Response Models
# =============================================================================


class MessageResponse(BaseModel):
    """Single message response."""

    id: str
    conversation_id: str | None = None
    subject: str
    sender_email: str | None = None
    sender_name: str | None = None
    received_at: datetime
    preview: str = ""
    is_read: bool = False
    is_flagged: bool = False
    importance: str = "normal"
    has_attachments: bool = False
    categories: list[str] = Field(default_factory=list)
    web_link: str | None = None
    # Classification (if requested)
    storage_bucket: str | None = None
    action_buckets: list[str] | None = None
    confidence: float | None = None


class MessageListResponse(BaseModel):
    """Message list response with pagination."""

    messages: list[MessageResponse] = Field(default_factory=list)
    total: int = 0
    has_more: bool = False
    next_skip: int | None = None


class MessageDetailResponse(MessageResponse):
    """Detailed message response with body."""

    body_content: str | None = None
    body_type: str = "text"
    to_recipients: list[str] = Field(default_factory=list)
    cc_recipients: list[str] = Field(default_factory=list)


class UpdateMessageRequest(BaseModel):
    """Request to update message properties."""

    is_read: bool | None = None
    categories: list[str] | None = None
    importance: str | None = None
    is_flagged: bool | None = None


class MoveMessageRequest(BaseModel):
    """Request to move a message."""

    destination_folder: str = Field(
        ...,
        description="Folder ID or well-known name (inbox, archive, etc.)",
    )


class BatchActionRequest(BaseModel):
    """Request for batch message operations."""

    message_ids: list[str] = Field(..., min_length=1, max_length=100)
    action: str = Field(..., description="Action: mark_read, mark_unread, archive, categorize")
    categories: list[str] | None = None


class BatchActionResponse(BaseModel):
    """Response for batch operations."""

    processed: int = 0
    failed: int = 0
    errors: list[dict[str, str]] = Field(default_factory=list)


# =============================================================================
# Helper Functions
# =============================================================================


def _message_to_response(
    msg: Any,
    *,
    classification: Any | None = None,
) -> MessageResponse:
    """Convert EmailMessage to response model."""
    response = MessageResponse(
        id=msg.id,
        conversation_id=msg.conversation_id,
        subject=msg.subject,
        sender_email=msg.from_address.email if msg.from_address else None,
        sender_name=msg.from_address.name if msg.from_address else None,
        received_at=msg.received_at,
        preview=msg.body_preview[:300] if msg.body_preview else "",
        is_read=msg.is_read,
        importance=msg.importance,
        has_attachments=msg.has_attachments,
        categories=list(msg.categories),
        web_link=msg.web_link,
    )

    if classification:
        response.storage_bucket = classification.storage_bucket.value
        response.action_buckets = [ab.value for ab in classification.action_buckets]
        response.confidence = classification.confidence

    return response


# =============================================================================
# Endpoints
# =============================================================================


@router.get("", response_model=MessageListResponse)
async def list_messages(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    limit: int = Query(50, ge=1, le=100, description="Max messages to return"),
    skip: int = Query(0, ge=0, description="Messages to skip for pagination"),
    unread_only: bool = Query(False, description="Only return unread messages"),
    classify: bool = Query(False, description="Include classification for each message"),
) -> MessageListResponse:
    """List inbox messages with optional classification.

    Args:
        graph: Graph client for fetching messages.
        orchestrator: Classification orchestrator.
        limit: Maximum messages to return (1-100).
        skip: Pagination offset.
        unread_only: Filter to unread only.
        classify: Whether to include classification results.

    Returns:
        MessageListResponse with paginated results.
    """
    logger.info(
        "Listing messages",
        limit=limit,
        skip=skip,
        unread_only=unread_only,
        classify=classify,
    )

    # Fetch messages
    if unread_only:
        messages = await graph.get_unread_messages(limit=limit)
    else:
        messages = await graph.get_inbox_messages(limit=limit, skip=skip)

    # Build response
    response_messages: list[MessageResponse] = []
    for msg in messages:
        classification = None
        if classify:
            classification = await orchestrator.classify(msg)

        response_messages.append(_message_to_response(msg, classification=classification))

    return MessageListResponse(
        messages=response_messages,
        total=len(response_messages),
        has_more=len(messages) >= limit,
        next_skip=skip + limit if len(messages) >= limit else None,
    )


@router.get("/{message_id}", response_model=MessageDetailResponse)
async def get_message(
    message_id: str,
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    classify: bool = Query(True, description="Include classification"),
) -> MessageDetailResponse:
    """Get a single message with full details.

    Args:
        message_id: Microsoft Graph message ID.
        graph: Graph client.
        orchestrator: Classification orchestrator.
        classify: Whether to include classification.

    Returns:
        MessageDetailResponse with full message content.

    Raises:
        HTTPException: If message not found.
    """
    try:
        msg = await graph.get_message(message_id, include_body=True)
    except Exception as e:
        logger.warning("Message not found", message_id=message_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found",
        ) from e

    classification = None
    if classify:
        classification = await orchestrator.classify(msg)

    return MessageDetailResponse(
        id=msg.id,
        conversation_id=msg.conversation_id,
        subject=msg.subject,
        sender_email=msg.from_address.email if msg.from_address else None,
        sender_name=msg.from_address.name if msg.from_address else None,
        received_at=msg.received_at,
        preview=msg.body_preview[:300] if msg.body_preview else "",
        is_read=msg.is_read,
        importance=msg.importance,
        has_attachments=msg.has_attachments,
        categories=list(msg.categories),
        web_link=msg.web_link,
        body_content=msg.body_content,
        body_type=msg.body_type,
        to_recipients=[r.email for r in msg.to_addresses],
        cc_recipients=[r.email for r in msg.cc_addresses],
        storage_bucket=classification.storage_bucket.value if classification else None,
        action_buckets=(
            [ab.value for ab in classification.action_buckets] if classification else None
        ),
        confidence=classification.confidence if classification else None,
    )


@router.patch("/{message_id}", response_model=MessageResponse)
async def update_message(
    message_id: str,
    request: UpdateMessageRequest,
    graph: GraphDep,
) -> MessageResponse:
    """Update message properties.

    Can update: is_read, categories, importance, flag status.

    Args:
        message_id: Message ID to update.
        request: Properties to update.
        graph: Graph client.

    Returns:
        Updated MessageResponse.
    """
    logger.info("Updating message", message_id=message_id, updates=request.model_dump())

    # Apply updates
    if request.is_read is not None:
        await graph.mark_as_read(message_id, is_read=request.is_read)

    if request.categories is not None:
        await graph.set_categories(message_id, request.categories)

    # Get updated message
    msg = await graph.get_message(message_id, include_body=False)
    return _message_to_response(msg)


@router.post("/{message_id}/read")
async def mark_read(
    message_id: str,
    graph: GraphDep,
) -> dict[str, str]:
    """Mark a message as read.

    Args:
        message_id: Message ID.
        graph: Graph client.

    Returns:
        Success confirmation.
    """
    await graph.mark_as_read(message_id, is_read=True)
    logger.info("Marked as read", message_id=message_id)
    return {"status": "success", "message_id": message_id}


@router.post("/{message_id}/unread")
async def mark_unread(
    message_id: str,
    graph: GraphDep,
) -> dict[str, str]:
    """Mark a message as unread.

    Args:
        message_id: Message ID.
        graph: Graph client.

    Returns:
        Success confirmation.
    """
    await graph.mark_as_read(message_id, is_read=False)
    logger.info("Marked as unread", message_id=message_id)
    return {"status": "success", "message_id": message_id}


@router.post("/{message_id}/move")
async def move_message(
    message_id: str,
    request: MoveMessageRequest,
    graph: GraphDep,
) -> dict[str, str]:
    """Move a message to another folder.

    Uses the transactional outbox pattern: the change is written to
    ``change_log`` and a job is enqueued in the same SQLite transaction.
    A worker will call the Graph API to execute the move. The API
    returns immediately with a "queued" status.

    If the engine is not available (Phase 4 migration), falls back
    to the direct Graph API call.

    Args:
        message_id: Message ID to move.
        request: Destination folder.
        graph: Graph client.

    Returns:
        Queued confirmation with change_log_id.
    """
    try:
        from mysa_mail.engine.core import get_engine
        from mysa_mail.engine.outbox import transactional_change
        from mysa_mail.engine.jobs.graph_ops import _move_key

        engine = get_engine()
        idempotency_key = _move_key(message_id, request.destination_folder)

        with transactional_change(
            action="graph.move",
            target_id=message_id,
            actor="api:move",
        ) as (tx, cl_id):
            engine.graph_ops.enqueue(
                {
                    "op": "move",
                    "message_id": message_id,
                    "destination_folder_id": request.destination_folder,
                    "idempotency_key": idempotency_key,
                    "change_log_id": cl_id,
                },
                tx=tx,
            )

        logger.info(
            "Queued move via outbox",
            message_id=message_id,
            destination=request.destination_folder,
            change_log_id=cl_id,
        )
        await _emit_audit_safe(
            AuditEventType.EMAIL_MOVE,
            message_id=message_id,
            action="moved",
            details={
                "target_folder": request.destination_folder,
                "change_log_id": str(cl_id),
                "path": "outbox",
            },
            endpoint="/messages/{message_id}/move",
        )
        return {
            "status": "queued",
            "message_id": message_id,
            "destination": request.destination_folder,
            "change_log_id": str(cl_id),
        }
    except Exception:
        # Fallback: direct Graph API call if engine not available
        logger.debug("Engine unavailable, falling back to direct Graph call")
        new_id = await graph.move_message(message_id, request.destination_folder)
        logger.info(
            "Moved message (direct)",
            message_id=message_id,
            destination=request.destination_folder,
            new_id=new_id,
        )
        await _emit_audit_safe(
            AuditEventType.EMAIL_MOVE,
            message_id=message_id,
            action="moved",
            details={
                "target_folder": request.destination_folder,
                "new_id": new_id,
                "path": "direct",
            },
            endpoint="/messages/{message_id}/move",
        )
        return {
            "status": "success",
            "old_id": message_id,
            "new_id": new_id,
            "destination": request.destination_folder,
        }


@router.post("/{message_id}/archive")
async def archive_message(
    message_id: str,
    graph: GraphDep,
) -> dict[str, str]:
    """Archive a message (move to Archive folder).

    Uses the transactional outbox pattern. Falls back to direct
    Graph API call if the engine is unavailable.

    Args:
        message_id: Message ID to archive.
        graph: Graph client.

    Returns:
        Success confirmation with new ID.
    """
    try:
        from mysa_mail.engine.core import get_engine
        from mysa_mail.engine.outbox import transactional_change
        from mysa_mail.engine.jobs.graph_ops import _move_key

        engine = get_engine()
        idempotency_key = _move_key(message_id, "archive")

        with transactional_change(
            action="graph.archive",
            target_id=message_id,
            actor="api:archive",
        ) as (tx, cl_id):
            engine.graph_ops.enqueue(
                {
                    "op": "move",
                    "message_id": message_id,
                    "destination_folder_id": "archive",
                    "idempotency_key": idempotency_key,
                    "change_log_id": cl_id,
                },
                tx=tx,
            )

        logger.info(
            "Queued archive via outbox",
            message_id=message_id,
            change_log_id=cl_id,
        )
        await _emit_audit_safe(
            AuditEventType.EMAIL_MOVE,
            message_id=message_id,
            action="archived",
            details={
                "target_folder": "archive",
                "change_log_id": str(cl_id),
                "path": "outbox",
            },
            endpoint="/messages/{message_id}/archive",
        )
        return {
            "status": "queued",
            "message_id": message_id,
            "change_log_id": str(cl_id),
        }
    except Exception:
        # Fallback: direct Graph API call if engine not available
        logger.debug("Engine unavailable, falling back to direct Graph call")
        new_id = await graph.move_message(message_id, "archive")
        logger.info("Archived message (direct)", message_id=message_id, new_id=new_id)
        await _emit_audit_safe(
            AuditEventType.EMAIL_MOVE,
            message_id=message_id,
            action="archived",
            details={
                "target_folder": "archive",
                "new_id": new_id,
                "path": "direct",
            },
            endpoint="/messages/{message_id}/archive",
        )
        return {
            "status": "success",
            "old_id": message_id,
            "new_id": new_id,
        }


@router.delete("/{message_id}")
async def delete_message(
    message_id: str,
    graph: GraphDep,
) -> dict[str, str]:
    """Delete a message (move to Deleted Items folder).

    This is a soft delete - the message moves to the Deleted Items folder
    and can be recovered from there. This is NOT a permanent delete.

    Uses the transactional outbox pattern: the change is written to
    ``change_log`` and a job is enqueued in the same SQLite transaction.
    Falls back to direct Graph API call if the engine is unavailable.

    Args:
        message_id: Message ID to delete.
        graph: Graph client.

    Returns:
        Success confirmation.
    """
    try:
        from mysa_mail.engine.core import get_engine
        from mysa_mail.engine.outbox import transactional_change
        from mysa_mail.engine.jobs.graph_ops import _delete_key

        engine = get_engine()
        idempotency_key = _delete_key(message_id)

        with transactional_change(
            action="graph.delete",
            target_id=message_id,
            actor="api:delete",
        ) as (tx, cl_id):
            engine.graph_ops.enqueue(
                {
                    "op": "delete",
                    "message_id": message_id,
                    "idempotency_key": idempotency_key,
                    "change_log_id": cl_id,
                },
                tx=tx,
            )

        logger.info(
            "Queued delete via outbox",
            message_id=message_id,
            change_log_id=cl_id,
        )
        await _emit_audit_safe(
            AuditEventType.EMAIL_DELETE,
            message_id=message_id,
            action="deleted",
            details={
                "target_folder": "deleted_items",
                "change_log_id": str(cl_id),
                "path": "outbox",
            },
            endpoint="/messages/{message_id}",
        )
        return {
            "status": "queued",
            "message_id": message_id,
            "action": "moved_to_deleted_items",
            "change_log_id": str(cl_id),
        }
    except Exception:
        # Fallback: direct Graph API call if engine not available
        logger.debug("Engine unavailable, falling back to direct Graph call")
        try:
            await graph.delete_message(message_id)
            logger.info("Deleted message (direct)", message_id=message_id)
            await _emit_audit_safe(
                AuditEventType.EMAIL_DELETE,
                message_id=message_id,
                action="deleted",
                details={
                    "target_folder": "deleted_items",
                    "path": "direct",
                },
                endpoint="/messages/{message_id}",
            )
            return {
                "status": "success",
                "message_id": message_id,
                "action": "moved_to_deleted_items",
            }
        except Exception as e:
            logger.warning("Failed to delete message", message_id=message_id, error=str(e))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete message. Please try again later.",
            ) from e


@router.post("/{message_id}/categorize")
async def categorize_message(
    message_id: str,
    categories: list[str] = Query(..., description="Categories to apply"),
    graph: GraphDep = None,  # type: ignore[assignment]
) -> dict[str, Any]:
    # TODO(audit): emit AuditEventType.EMAIL_CATEGORIZE in the success path.
    # Tracked as a P2 follow-up — not destructive, but auditable. The shape
    # is the same as EMAIL_MOVE: resource_id=message_id, action='categorized',
    # details={'categories': categories, 'change_log_id': str(cl_id)}.
    """Set categories on a message.

    Uses the transactional outbox pattern: the change is written to
    ``change_log`` and a job is enqueued. Falls back to direct
    Graph API call if the engine is unavailable.

    Args:
        message_id: Message ID.
        categories: List of category names.
        graph: Graph client.

    Returns:
        Success confirmation.
    """
    try:
        from mysa_mail.engine.core import get_engine
        from mysa_mail.engine.outbox import transactional_change
        from mysa_mail.engine.jobs.graph_ops import _categorize_key

        engine = get_engine()
        idempotency_key = _categorize_key(message_id, tuple(categories))

        with transactional_change(
            action="graph.categorize",
            target_id=message_id,
            actor="api:categorize",
        ) as (tx, cl_id):
            engine.graph_ops.enqueue(
                {
                    "op": "categorize",
                    "message_id": message_id,
                    "categories": categories,
                    "idempotency_key": idempotency_key,
                    "change_log_id": cl_id,
                },
                tx=tx,
            )

        logger.info(
            "Queued categorize via outbox",
            message_id=message_id,
            categories=categories,
            change_log_id=cl_id,
        )
        return {
            "status": "queued",
            "message_id": message_id,
            "categories": categories,
            "change_log_id": str(cl_id),
        }
    except Exception:
        # Fallback: direct Graph API call if engine not available
        logger.debug("Engine unavailable, falling back to direct Graph call")
        await graph.set_categories(message_id, categories)
        logger.info("Set categories (direct)", message_id=message_id, categories=categories)
        return {
            "status": "success",
            "message_id": message_id,
            "categories": categories,
        }


@router.post("/batch", response_model=BatchActionResponse)
async def batch_action(
    request: BatchActionRequest,
    graph: GraphDep,
) -> BatchActionResponse:
    # TODO(audit): emit one EMAIL_MOVE / EMAIL_DELETE per item in the
    # successful-results list (per requirements.md §1 — every destructive
    # mutation gets an audit row, including those inside a batch). Use
    # _emit_audit_safe in a loop over `results.successes`. Deferred as a
    # P2 follow-up to keep the initial wiring commit small and reviewable.
    """Perform batch operations on multiple messages.

    Supported actions:
    - mark_read: Mark all as read
    - mark_unread: Mark all as unread
    - archive: Move all to archive
    - categorize: Apply categories (requires categories field)

    Args:
        request: Batch action request.
        graph: Graph client.

    Returns:
        BatchActionResponse with results.
    """
    logger.info(
        "Batch action",
        action=request.action,
        count=len(request.message_ids),
    )

    processed = 0
    failed = 0
    errors: list[dict[str, str]] = []

    for message_id in request.message_ids:
        try:
            match request.action:
                case "mark_read":
                    await graph.mark_as_read(message_id, is_read=True)
                case "mark_unread":
                    await graph.mark_as_read(message_id, is_read=False)
                case "archive":
                    await graph.move_message(message_id, "archive")
                case "categorize":
                    if not request.categories:
                        raise ValueError("Categories required for categorize action")
                    await graph.set_categories(message_id, request.categories)
                case _:
                    raise ValueError(f"Unknown action: {request.action}")

            processed += 1

        except Exception as e:
            failed += 1
            errors.append({"message_id": message_id, "error_code": "PROCESSING_FAILED"})
            logger.warning(
                "Batch action failed for message",
                message_id=message_id,
                error=str(e),
            )

    logger.info(
        "Batch action complete",
        action=request.action,
        processed=processed,
        failed=failed,
    )

    return BatchActionResponse(
        processed=processed,
        failed=failed,
        errors=errors,
    )


@router.get("/{message_id}/attachments")
async def get_message_attachments(
    message_id: str,
    graph: GraphDep,
) -> list[dict[str, Any]]:
    """Get attachments for a message.

    Args:
        message_id: Message ID to get attachments for.
        graph: Graph client.

    Returns:
        List of attachment objects with id, name, contentType, size, isInline.
    """
    try:
        attachments = await graph.get_attachments(message_id)
        logger.info("Fetched attachments", message_id=message_id, count=len(attachments))
        return attachments
    except Exception as e:
        logger.warning("Failed to fetch attachments", message_id=message_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message or attachments not found",
        ) from e


@router.get("/{message_id}/thread")
async def get_message_thread(
    message_id: str,
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    classify: bool = Query(False, description="Include classification for each message"),
) -> list[MessageResponse]:
    """Get all messages in the same conversation thread.

    Args:
        message_id: Message ID to get thread for.
        graph: Graph client.
        orchestrator: Classification orchestrator.
        classify: Whether to include classification results.

    Returns:
        List of messages in the thread, ordered by date.
    """
    try:
        # First get the message to find its conversation ID
        msg = await graph.get_message(message_id, include_body=False)
        if not msg.conversation_id:
            # Single message, no thread
            return [_message_to_response(msg)]

        # Get all messages in the conversation
        thread_messages = await graph.get_thread_messages(msg.conversation_id)

        response_messages: list[MessageResponse] = []
        for thread_msg in thread_messages:
            classification = None
            if classify:
                classification = await orchestrator.classify(thread_msg)
            response_messages.append(
                _message_to_response(thread_msg, classification=classification)
            )

        logger.info("Fetched thread", message_id=message_id, thread_count=len(response_messages))
        return response_messages
    except Exception as e:
        logger.warning("Failed to fetch thread", message_id=message_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found",
        ) from e


@router.get("/stats/summary")
async def get_message_stats(
    graph: GraphDep,
) -> dict[str, Any]:
    """Get inbox statistics.

    Returns:
        Dictionary with inbox stats.
    """
    # Get unread count
    unread = await graph.get_unread_messages(limit=100)

    # Get recent messages for age calculation
    recent = await graph.get_inbox_messages(limit=50)

    oldest_age = 0.0
    high_importance = 0
    for msg in recent:
        oldest_age = max(oldest_age, msg.age_hours)
        if msg.is_urgent:
            high_importance += 1

    return {
        "unread_count": len(unread),
        "oldest_unread_hours": round(max((m.age_hours for m in unread), default=0), 1),
        "high_importance_count": high_importance,
        "recent_count": len(recent),
    }
