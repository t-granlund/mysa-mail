"""Subscription management API endpoints.

This module provides endpoints for managing email subscriptions,
including listing, keeping, and unsubscribing.
"""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from mysa_mail.api.deps import ApprovalWorkflowDep, SubscriptionManagerDep
from mysa_mail.models.subscription import (
    SubscriptionCard,
    SubscriptionStatus,
    SubscriptionSummary,
)
from mysa_mail.utils.logging import get_logger
from mysa_mail.workflows.approval import ApprovalAction

logger = get_logger(__name__)
router = APIRouter(prefix="/subscriptions")


class SubscriptionResponse(BaseModel):
    """Subscription card response."""

    id: str
    sender_domain: str
    sender_email: str
    display_name: str
    status: str
    frequency: str
    message_count: int
    unread_count: int
    engagement_score: float
    read_rate: float
    unsubscribe_link: str | None
    sample_subjects: list[str]
    tags: list[str]

    @classmethod
    def from_card(cls, card: SubscriptionCard) -> "SubscriptionResponse":
        """Create response from SubscriptionCard."""
        return cls(
            id=str(card.id),
            sender_domain=card.sender_domain,
            sender_email=card.sender_email,
            display_name=card.effective_display_name,
            status=card.status.value,
            frequency=card.frequency.value,
            message_count=card.message_count,
            unread_count=card.unread_count,
            engagement_score=card.engagement_score,
            read_rate=card.read_rate,
            unsubscribe_link=card.unsubscribe_link,
            sample_subjects=card.sample_subjects,
            tags=list(card.tags),
        )


class SubscriptionListResponse(BaseModel):
    """List of subscriptions response."""

    subscriptions: list[SubscriptionResponse]
    summary: SubscriptionSummary


class SubscriptionActionRequest(BaseModel):
    """Request for subscription action."""

    note: str | None = None


@router.get("", response_model=SubscriptionListResponse)
async def list_subscriptions(
    manager: SubscriptionManagerDep,
    status_filter: SubscriptionStatus | None = None,
) -> SubscriptionListResponse:
    """List all subscription cards.

    Args:
        manager: Subscription manager instance.
        status_filter: Optional status filter.

    Returns:
        SubscriptionListResponse with all cards.
    """
    cards = await manager.get_all_cards(status=status_filter)
    summary = await manager.get_summary()

    return SubscriptionListResponse(
        subscriptions=[SubscriptionResponse.from_card(c) for c in cards],
        summary=summary,
    )


@router.get("/pending", response_model=list[SubscriptionResponse])
async def get_pending_subscriptions(
    manager: SubscriptionManagerDep,
) -> list[SubscriptionResponse]:
    """Get subscriptions pending review.

    Args:
        manager: Subscription manager instance.

    Returns:
        List of pending SubscriptionResponse.
    """
    cards = await manager.get_pending_review()
    return [SubscriptionResponse.from_card(c) for c in cards]


@router.get("/{subscription_id}", response_model=SubscriptionResponse)
async def get_subscription(
    subscription_id: str,
    manager: SubscriptionManagerDep,
) -> SubscriptionResponse:
    """Get a subscription by ID.

    Args:
        subscription_id: UUID of the subscription.
        manager: Subscription manager instance.

    Returns:
        SubscriptionResponse.

    Raises:
        HTTPException: If subscription not found.
    """
    try:
        uuid = UUID(subscription_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid subscription ID format",
        ) from e

    card = await manager.get_card(uuid)
    if not card:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found",
        )

    return SubscriptionResponse.from_card(card)


@router.post("/{subscription_id}/keep", response_model=SubscriptionResponse)
async def keep_subscription(
    subscription_id: str,
    manager: SubscriptionManagerDep,
) -> SubscriptionResponse:
    """Mark a subscription as kept.

    Args:
        subscription_id: UUID of the subscription.
        manager: Subscription manager instance.

    Returns:
        Updated SubscriptionResponse.

    Raises:
        HTTPException: If subscription not found.
    """
    try:
        uuid = UUID(subscription_id)
        card = await manager.keep_subscription(uuid)
        logger.info("Subscription kept", subscription_id=subscription_id)
        return SubscriptionResponse.from_card(card)
    except ValueError as e:
        logger.warning("Keep subscription failed", subscription_id=subscription_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found or action failed",
        ) from e


@router.post("/{subscription_id}/unsubscribe", response_model=SubscriptionResponse)
async def unsubscribe(
    subscription_id: str,
    request: SubscriptionActionRequest,
    manager: SubscriptionManagerDep,
    approval_workflow: ApprovalWorkflowDep,
) -> SubscriptionResponse:
    """Request unsubscription from a subscription.

    This creates an approval request for the unsubscribe action.

    Args:
        subscription_id: UUID of the subscription.
        request: Action request with optional note.
        manager: Subscription manager instance.
        approval_workflow: Approval workflow for tracking.

    Returns:
        Updated SubscriptionResponse.

    Raises:
        HTTPException: If subscription not found.
    """
    try:
        uuid = UUID(subscription_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid subscription ID format",
        ) from e

    card = await manager.get_card(uuid)
    if not card:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found",
        )

    # Create approval request
    await approval_workflow.create_approval(
        action=ApprovalAction.UNSUBSCRIBE,
        target_id=subscription_id,
        target_description=f"Unsubscribe from {card.effective_display_name}",
        details={
            "sender_email": card.sender_email,
            "unsubscribe_link": card.unsubscribe_link,
            "note": request.note,
        },
    )

    # Update status
    updated = await manager.unsubscribe(uuid)
    logger.info("Unsubscribe requested", subscription_id=subscription_id)

    return SubscriptionResponse.from_card(updated)


@router.post("/{subscription_id}/block", response_model=SubscriptionResponse)
async def block_subscription(
    subscription_id: str,
    manager: SubscriptionManagerDep,
) -> SubscriptionResponse:
    """Block a subscription sender.

    Args:
        subscription_id: UUID of the subscription.
        manager: Subscription manager instance.

    Returns:
        Updated SubscriptionResponse.

    Raises:
        HTTPException: If subscription not found.
    """
    try:
        uuid = UUID(subscription_id)
        card = await manager.block_sender(uuid)
        logger.info("Subscription blocked", subscription_id=subscription_id)
        return SubscriptionResponse.from_card(card)
    except ValueError as e:
        logger.warning("Block subscription failed", subscription_id=subscription_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found or action failed",
        ) from e


@router.get("/summary/stats")
async def get_subscription_stats(
    manager: SubscriptionManagerDep,
) -> dict[str, Any]:
    """Get subscription statistics.

    Returns:
        Dictionary with subscription stats.
    """
    summary = await manager.get_summary()
    return summary.model_dump()
