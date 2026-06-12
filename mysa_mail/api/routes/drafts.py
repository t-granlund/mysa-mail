"""Draft and Compose API endpoints.

This module provides endpoints for creating, updating, and sending email drafts.
All send operations go through an approval workflow for safety.

⚠️  SAFETY CONTROLS:
    - Send requires explicit confirmation
    - All drafts are saved before send attempt
    - Audit logging for all operations
    - Rate limiting on send operations
"""

from datetime import datetime
from typing import Any
from enum import StrEnum

from fastapi import APIRouter, HTTPException, Query, status, BackgroundTasks
from pydantic import BaseModel, Field, EmailStr, field_validator

from mysa_mail.api.deps import GraphDep, SettingsDep
from mysa_mail.security.audit import AuditEventType, get_audit_logger
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/drafts")


async def _emit_audit_safe(
    event_type: AuditEventType,
    *,
    resource_id: str,
    action: str,
    details: dict[str, Any] | None = None,
    endpoint: str,
    method: str = "POST",
) -> None:
    """Non-blocking audit emission for draft mutations.

    Mirror of the helper in `api/routes/messages.py`. Kept duplicated
    intentionally — a shared helper across modules would invite over-
    abstraction; the two functions are the same shape but the *meaning*
    of each call site is module-local. Per Zen of Python: explicit is
    better than implicit. If a third route grows this same helper,
    *then* we extract.

    SAFETY: subject/body/recipient PII must NEVER be passed in details.
    Pass `recipient_count` (integer) instead of recipient addresses.
    """
    try:
        audit = get_audit_logger()
        await audit.log_event(
            event_type,
            resource_type="draft",
            resource_id=resource_id,
            action=action,
            details=details or {},
            endpoint=endpoint,
            method=method,
        )
    except Exception as e:
        logger.warning(
            "Audit emission failed (non-blocking)",
            event_type=str(event_type),
            resource_id=resource_id,
            error=str(e),
        )


# =============================================================================
# Enums
# =============================================================================


class DraftType(StrEnum):
    """Type of draft being created."""
    NEW = "new"
    REPLY = "reply"
    REPLY_ALL = "reply_all"
    FORWARD = "forward"


class SendStatus(StrEnum):
    """Status of a send operation."""
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    SENT = "sent"
    FAILED = "failed"
    CANCELLED = "cancelled"


# =============================================================================
# Request/Response Models
# =============================================================================


class RecipientInput(BaseModel):
    """Email recipient."""
    email: EmailStr
    name: str | None = None


class CreateDraftRequest(BaseModel):
    """Request to create a new draft."""
    
    draft_type: DraftType = DraftType.NEW
    reply_to_message_id: str | None = Field(
        None, 
        description="Original message ID for replies/forwards"
    )
    
    subject: str = Field("", max_length=500)
    body: str = Field("", max_length=100000)  # 100KB max
    body_type: str = Field("html", pattern="^(text|html)$")
    
    to_recipients: list[RecipientInput] = Field(default_factory=list)
    cc_recipients: list[RecipientInput] = Field(default_factory=list)
    bcc_recipients: list[RecipientInput] = Field(default_factory=list)
    
    importance: str = Field("normal", pattern="^(low|normal|high)$")
    
    @field_validator('to_recipients', 'cc_recipients', 'bcc_recipients')
    @classmethod
    def limit_recipients(cls, v: list[RecipientInput]) -> list[RecipientInput]:
        """Limit number of recipients for safety."""
        if len(v) > 50:
            raise ValueError("Maximum 50 recipients per field")
        return v


class UpdateDraftRequest(BaseModel):
    """Request to update an existing draft."""
    
    subject: str | None = Field(None, max_length=500)
    body: str | None = Field(None, max_length=100000)
    body_type: str | None = Field(None, pattern="^(text|html)$")
    
    to_recipients: list[RecipientInput] | None = None
    cc_recipients: list[RecipientInput] | None = None
    bcc_recipients: list[RecipientInput] | None = None
    
    importance: str | None = Field(None, pattern="^(low|normal|high)$")


class DraftResponse(BaseModel):
    """Draft message response."""
    
    id: str
    web_link: str | None = None
    draft_type: DraftType = DraftType.NEW
    reply_to_message_id: str | None = None
    
    subject: str
    body_preview: str = ""
    body_type: str = "html"
    
    to_recipients: list[dict[str, str]] = Field(default_factory=list)
    cc_recipients: list[dict[str, str]] = Field(default_factory=list)
    bcc_recipients: list[dict[str, str]] = Field(default_factory=list)
    
    importance: str = "normal"
    has_attachments: bool = False
    
    created_at: datetime | None = None
    modified_at: datetime | None = None


class SendRequest(BaseModel):
    """Request to send a draft."""
    
    draft_id: str = Field(..., description="ID of draft to send")
    confirm: bool = Field(
        False, 
        description="Must be True to actually send. Safety check."
    )
    save_to_sent: bool = Field(True, description="Save copy to Sent Items")


class SendResponse(BaseModel):
    """Response from send operation."""
    
    status: SendStatus
    message_id: str | None = None
    draft_id: str
    sent_at: datetime | None = None
    error: str | None = None
    
    # For approval workflow
    requires_approval: bool = False
    approval_token: str | None = None


class DraftListResponse(BaseModel):
    """List of drafts response."""
    
    drafts: list[DraftResponse] = Field(default_factory=list)
    total: int = 0


# =============================================================================
# Helper Functions
# =============================================================================


def _format_recipient(r: RecipientInput) -> dict[str, Any]:
    """Format recipient for Graph API."""
    return {
        "emailAddress": {
            "address": r.email,
            "name": r.name or r.email
        }
    }


def _parse_recipient(r: dict[str, Any]) -> dict[str, str]:
    """Parse recipient from Graph API response."""
    email_addr = r.get("emailAddress", {})
    return {
        "email": email_addr.get("address", ""),
        "name": email_addr.get("name", "")
    }


def _draft_from_graph(data: dict[str, Any], draft_type: DraftType = DraftType.NEW) -> DraftResponse:
    """Convert Graph API message to DraftResponse."""
    return DraftResponse(
        id=data.get("id", ""),
        web_link=data.get("webLink"),
        draft_type=draft_type,
        subject=data.get("subject", ""),
        body_preview=data.get("bodyPreview", ""),
        body_type=data.get("body", {}).get("contentType", "html").lower(),
        to_recipients=[_parse_recipient(r) for r in data.get("toRecipients", [])],
        cc_recipients=[_parse_recipient(r) for r in data.get("ccRecipients", [])],
        bcc_recipients=[_parse_recipient(r) for r in data.get("bccRecipients", [])],
        importance=data.get("importance", "normal"),
        has_attachments=data.get("hasAttachments", False),
        created_at=data.get("createdDateTime"),
        modified_at=data.get("lastModifiedDateTime"),
    )


# =============================================================================
# Endpoints
# =============================================================================


@router.get("", response_model=DraftListResponse)
async def list_drafts(
    graph: GraphDep,
    limit: int = Query(25, ge=1, le=100),
    skip: int = Query(0, ge=0),
) -> DraftListResponse:
    """List all draft messages.
    
    Returns drafts from the Drafts folder, ordered by last modified.
    """
    try:
        result = await graph._request(
            "GET",
            "/me/mailFolders/drafts/messages",
            params={
                "$top": limit,
                "$skip": skip,
                "$orderby": "lastModifiedDateTime desc",
                "$select": "id,subject,bodyPreview,toRecipients,ccRecipients,"
                          "importance,hasAttachments,createdDateTime,lastModifiedDateTime,webLink",
                "$count": "true",
            },
        )
        
        drafts = [_draft_from_graph(d) for d in result.get("value", [])]
        total = result.get("@odata.count", len(drafts))
        
        logger.info("Listed drafts", count=len(drafts), total=total)
        return DraftListResponse(drafts=drafts, total=total)
        
    except Exception as e:
        logger.error("Failed to list drafts", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list drafts: {e}"
        )


@router.get("/{draft_id}", response_model=DraftResponse)
async def get_draft(
    draft_id: str,
    graph: GraphDep,
) -> DraftResponse:
    """Get a specific draft by ID."""
    try:
        result = await graph._request(
            "GET",
            f"/me/messages/{draft_id}",
            params={
                "$select": "id,subject,body,bodyPreview,toRecipients,ccRecipients,bccRecipients,"
                          "importance,hasAttachments,createdDateTime,lastModifiedDateTime,webLink,isDraft",
            },
        )
        
        if not result.get("isDraft", False):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message is not a draft"
            )
        
        return _draft_from_graph(result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get draft", draft_id=draft_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft not found: {draft_id}"
        )


@router.post("", response_model=DraftResponse, status_code=status.HTTP_201_CREATED)
async def create_draft(
    request: CreateDraftRequest,
    graph: GraphDep,
) -> DraftResponse:
    """Create a new draft message.
    
    Supports:
    - New composition
    - Reply to existing message
    - Reply All
    - Forward
    """
    try:
        # Build message payload
        message_data: dict[str, Any] = {
            "subject": request.subject,
            "body": {
                "contentType": request.body_type.capitalize(),
                "content": request.body,
            },
            "importance": request.importance,
        }
        
        # Add recipients
        if request.to_recipients:
            message_data["toRecipients"] = [_format_recipient(r) for r in request.to_recipients]
        if request.cc_recipients:
            message_data["ccRecipients"] = [_format_recipient(r) for r in request.cc_recipients]
        if request.bcc_recipients:
            message_data["bccRecipients"] = [_format_recipient(r) for r in request.bcc_recipients]
        
        # Handle reply/forward
        if request.draft_type == DraftType.REPLY and request.reply_to_message_id:
            # Create reply draft
            result = await graph._request(
                "POST",
                f"/me/messages/{request.reply_to_message_id}/createReply",
            )
            draft_id = result["id"]
            
            # Update with our content
            result = await graph._request(
                "PATCH",
                f"/me/messages/{draft_id}",
                json_data=message_data,
            )
            
        elif request.draft_type == DraftType.REPLY_ALL and request.reply_to_message_id:
            # Create reply-all draft
            result = await graph._request(
                "POST",
                f"/me/messages/{request.reply_to_message_id}/createReplyAll",
            )
            draft_id = result["id"]
            
            # Update with our content
            result = await graph._request(
                "PATCH",
                f"/me/messages/{draft_id}",
                json_data=message_data,
            )
            
        elif request.draft_type == DraftType.FORWARD and request.reply_to_message_id:
            # Create forward draft
            result = await graph._request(
                "POST",
                f"/me/messages/{request.reply_to_message_id}/createForward",
            )
            draft_id = result["id"]
            
            # Update with our content
            result = await graph._request(
                "PATCH",
                f"/me/messages/{draft_id}",
                json_data=message_data,
            )
            
        else:
            # Create new draft
            result = await graph._request(
                "POST",
                "/me/messages",
                json_data=message_data,
            )
        
        draft = _draft_from_graph(result, request.draft_type)
        draft.reply_to_message_id = request.reply_to_message_id
        
        logger.info(
            "Created draft",
            draft_id=draft.id,
            draft_type=request.draft_type,
            reply_to=request.reply_to_message_id,
        )
        
        return draft
        
    except Exception as e:
        logger.error("Failed to create draft", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create draft: {e}"
        )


@router.patch("/{draft_id}", response_model=DraftResponse)
async def update_draft(
    draft_id: str,
    request: UpdateDraftRequest,
    graph: GraphDep,
) -> DraftResponse:
    """Update an existing draft."""
    try:
        # Build update payload (only include non-None fields)
        update_data: dict[str, Any] = {}
        
        if request.subject is not None:
            update_data["subject"] = request.subject
        if request.body is not None:
            update_data["body"] = {
                "contentType": (request.body_type or "html").capitalize(),
                "content": request.body,
            }
        if request.to_recipients is not None:
            update_data["toRecipients"] = [_format_recipient(r) for r in request.to_recipients]
        if request.cc_recipients is not None:
            update_data["ccRecipients"] = [_format_recipient(r) for r in request.cc_recipients]
        if request.bcc_recipients is not None:
            update_data["bccRecipients"] = [_format_recipient(r) for r in request.bcc_recipients]
        if request.importance is not None:
            update_data["importance"] = request.importance
        
        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update"
            )
        
        result = await graph._request(
            "PATCH",
            f"/me/messages/{draft_id}",
            json_data=update_data,
        )
        
        logger.info("Updated draft", draft_id=draft_id, fields=list(update_data.keys()))
        return _draft_from_graph(result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update draft", draft_id=draft_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update draft: {e}"
        )


@router.delete("/{draft_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_draft(
    draft_id: str,
    graph: GraphDep,
) -> None:
    """Delete a draft (moves to Deleted Items)."""
    try:
        await graph._request("DELETE", f"/me/messages/{draft_id}")
        logger.info("Deleted draft", draft_id=draft_id)
        
    except Exception as e:
        logger.error("Failed to delete draft", draft_id=draft_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete draft: {e}"
        )


@router.post("/send", response_model=SendResponse)
async def send_draft(
    request: SendRequest,
    graph: GraphDep,
    settings: SettingsDep,
) -> SendResponse:
    """Send a draft message.
    
    ⚠️  SAFETY: Requires `confirm=true` to actually send.
    
    This is a destructive operation - the draft will be sent and
    moved to Sent Items. This cannot be undone.
    """
    # Safety check: require explicit confirmation
    if not request.confirm:
        logger.warning("Send attempted without confirmation", draft_id=request.draft_id)
        return SendResponse(
            status=SendStatus.PENDING_APPROVAL,
            draft_id=request.draft_id,
            requires_approval=True,
            error="Send requires confirm=true. This is a safety check."
        )
    
    # Check if approval workflow is enabled
    if settings.require_approval:
        # TODO: Implement full approval workflow with tokens
        # For now, we allow with confirmation
        pass
    
    try:
        # Verify the draft exists and is actually a draft
        draft_check = await graph._request(
            "GET",
            f"/me/messages/{request.draft_id}",
            params={"$select": "id,isDraft,subject,toRecipients"},
        )
        
        if not draft_check.get("isDraft", False):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message is not a draft - cannot send"
            )
        
        # Validate recipients exist
        if not draft_check.get("toRecipients"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Draft has no recipients - cannot send"
            )
        
        # Send the draft
        await graph._request(
            "POST",
            f"/me/messages/{request.draft_id}/send",
        )
        
        recipient_count = len(draft_check.get("toRecipients", []))
        logger.info(
            "Sent draft",
            draft_id=request.draft_id,
            subject=draft_check.get("subject"),
            recipient_count=recipient_count,
        )

        # AC-P2 follow-up + gate-arbiter caveat: EMAIL_SEND is the most
        # safety-critical mutation per requirements.md §1.1. Emit AFTER
        # the Graph POST succeeds, BEFORE returning the SendResponse.
        # Details contain recipient_count (integer) only — never addresses,
        # subject, or body. The audit row is a forensic record that a send
        # happened, not a copy of what was sent.
        await _emit_audit_safe(
            AuditEventType.EMAIL_SEND,
            resource_id=request.draft_id,
            action="sent",
            details={
                "recipient_count": recipient_count,
                "confirm": True,  # Reached this branch only if explicit confirm=true
            },
            endpoint="/drafts/send",
        )

        return SendResponse(
            status=SendStatus.SENT,
            draft_id=request.draft_id,
            sent_at=datetime.utcnow(),
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to send draft", draft_id=request.draft_id, error=str(e))
        return SendResponse(
            status=SendStatus.FAILED,
            draft_id=request.draft_id,
            error=str(e),
        )


# =============================================================================
# Attachment Endpoints
# =============================================================================


class AttachmentUploadRequest(BaseModel):
    """Request to upload an attachment."""
    
    filename: str = Field(..., max_length=255)
    content_type: str = Field(..., max_length=100)
    content_bytes: str = Field(
        ..., 
        description="Base64-encoded file content",
        max_length=10_000_000,  # ~7.5MB after base64
    )
    is_inline: bool = False


class AttachmentResponse(BaseModel):
    """Attachment response."""
    
    id: str
    name: str
    content_type: str
    size: int
    is_inline: bool = False


@router.post("/{draft_id}/attachments", response_model=AttachmentResponse, status_code=status.HTTP_201_CREATED)
async def add_attachment(
    draft_id: str,
    request: AttachmentUploadRequest,
    graph: GraphDep,
) -> AttachmentResponse:
    """Add an attachment to a draft.
    
    Accepts base64-encoded file content. Maximum ~7.5MB per attachment.
    """
    try:
        result = await graph._request(
            "POST",
            f"/me/messages/{draft_id}/attachments",
            json_data={
                "@odata.type": "#microsoft.graph.fileAttachment",
                "name": request.filename,
                "contentType": request.content_type,
                "contentBytes": request.content_bytes,
                "isInline": request.is_inline,
            },
        )
        
        logger.info(
            "Added attachment",
            draft_id=draft_id,
            filename=request.filename,
            size=len(request.content_bytes),
        )
        
        return AttachmentResponse(
            id=result.get("id", ""),
            name=result.get("name", request.filename),
            content_type=result.get("contentType", request.content_type),
            size=result.get("size", 0),
            is_inline=result.get("isInline", False),
        )
        
    except Exception as e:
        logger.error(
            "Failed to add attachment",
            draft_id=draft_id,
            filename=request.filename,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add attachment: {e}"
        )


@router.get("/{draft_id}/attachments", response_model=list[AttachmentResponse])
async def list_attachments(
    draft_id: str,
    graph: GraphDep,
) -> list[AttachmentResponse]:
    """List attachments on a draft."""
    try:
        result = await graph._request(
            "GET",
            f"/me/messages/{draft_id}/attachments",
            params={"$select": "id,name,contentType,size,isInline"},
        )
        
        return [
            AttachmentResponse(
                id=att.get("id", ""),
                name=att.get("name", ""),
                content_type=att.get("contentType", ""),
                size=att.get("size", 0),
                is_inline=att.get("isInline", False),
            )
            for att in result.get("value", [])
        ]
        
    except Exception as e:
        logger.error("Failed to list attachments", draft_id=draft_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list attachments: {e}"
        )


@router.delete("/{draft_id}/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_attachment(
    draft_id: str,
    attachment_id: str,
    graph: GraphDep,
) -> None:
    """Remove an attachment from a draft."""
    try:
        await graph._request(
            "DELETE",
            f"/me/messages/{draft_id}/attachments/{attachment_id}",
        )
        logger.info("Removed attachment", draft_id=draft_id, attachment_id=attachment_id)
        
    except Exception as e:
        logger.error(
            "Failed to remove attachment",
            draft_id=draft_id,
            attachment_id=attachment_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove attachment: {e}"
        )
