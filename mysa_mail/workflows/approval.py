"""Approval workflow for email operations.

This module provides the approval workflow system for actions that
require human confirmation before execution.

Example:
    >>> workflow = ApprovalWorkflow()
    >>> pending = await workflow.create_approval(
    ...     action="unsubscribe",
    ...     target_id=str(subscription_id),
    ... )
    >>> await workflow.approve(pending.id, user_id="user@example.com")
"""

from datetime import UTC, datetime, timedelta
from enum import StrEnum, auto
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class ApprovalStatus(StrEnum):
    """Status of an approval request."""

    PENDING = auto()
    APPROVED = auto()
    REJECTED = auto()
    EXPIRED = auto()
    CANCELLED = auto()


class ApprovalAction(StrEnum):
    """Types of actions requiring approval."""

    UNSUBSCRIBE = auto()
    DELETE_MESSAGES = auto()
    MOVE_BATCH = auto()
    CREATE_RULE = auto()
    BLOCK_SENDER = auto()
    BULK_ARCHIVE = auto()


class PendingApproval(BaseModel):
    """A pending approval request.

    Attributes:
        id: Unique identifier for this approval.
        action: Type of action requesting approval.
        target_id: ID of the target (message, subscription, etc.).
        target_description: Human-readable description of target.
        details: Additional action-specific details.
        status: Current approval status.
        requested_at: When approval was requested.
        expires_at: When approval request expires.
        requested_by: Who requested the action.
        reviewed_by: Who reviewed the approval.
        reviewed_at: When the approval was reviewed.
        review_note: Optional note from reviewer.
    """

    model_config = ConfigDict(frozen=False)

    id: UUID = Field(default_factory=uuid4, description="Approval ID")
    action: ApprovalAction = Field(..., description="Action type")
    target_id: str = Field(..., description="Target ID")
    target_description: str = Field(default="", description="Target description")

    details: dict[str, Any] = Field(default_factory=dict, description="Action details")

    status: ApprovalStatus = Field(default=ApprovalStatus.PENDING, description="Status")

    # Timestamps
    requested_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Request timestamp",
    )
    expires_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC) + timedelta(days=7),
        description="Expiration timestamp",
    )

    # Review info
    requested_by: str | None = Field(default=None, description="Requester")
    reviewed_by: str | None = Field(default=None, description="Reviewer")
    reviewed_at: datetime | None = Field(default=None, description="Review timestamp")
    review_note: str | None = Field(default=None, description="Review note")

    @property
    def is_pending(self) -> bool:
        """Check if still pending review."""
        return self.status == ApprovalStatus.PENDING

    @property
    def is_expired(self) -> bool:
        """Check if approval has expired."""
        return datetime.now(UTC) > self.expires_at.replace(tzinfo=UTC)


class ApprovalWorkflow:
    """Manages approval workflow for sensitive actions.

    Provides methods for creating, reviewing, and executing
    approval-gated actions.

    Attributes:
        _pending: In-memory storage of pending approvals.
    """

    def __init__(self) -> None:
        """Initialize approval workflow."""
        # In production, this would use the database
        self._pending: dict[UUID, PendingApproval] = {}

    async def create_approval(
        self,
        action: ApprovalAction,
        target_id: str,
        target_description: str = "",
        details: dict[str, Any] | None = None,
        requested_by: str | None = None,
        expires_in_days: int = 7,
    ) -> PendingApproval:
        """Create a new pending approval request.

        Args:
            action: Type of action requiring approval.
            target_id: ID of the target item.
            target_description: Human-readable description.
            details: Additional action details.
            requested_by: Who is requesting the action.
            expires_in_days: Days until expiration.

        Returns:
            Created PendingApproval.
        """
        approval = PendingApproval(
            action=action,
            target_id=target_id,
            target_description=target_description,
            details=details or {},
            requested_by=requested_by,
            expires_at=datetime.now(UTC) + timedelta(days=expires_in_days),
        )

        self._pending[approval.id] = approval

        logger.info(
            "Created approval request",
            approval_id=str(approval.id),
            action=action.value,
            target=target_id,
        )

        return approval

    async def get_approval(self, approval_id: UUID) -> PendingApproval | None:
        """Get an approval by ID.

        Args:
            approval_id: UUID of the approval.

        Returns:
            PendingApproval or None if not found.
        """
        return self._pending.get(approval_id)

    async def get_pending_approvals(
        self,
        action: ApprovalAction | None = None,
    ) -> list[PendingApproval]:
        """Get all pending approval requests.

        Args:
            action: Optional filter by action type.

        Returns:
            List of pending approvals.
        """
        # First, update expired items
        await self._check_expirations()

        approvals = [
            a for a in self._pending.values()
            if a.status == ApprovalStatus.PENDING
        ]

        if action:
            approvals = [a for a in approvals if a.action == action]

        return sorted(approvals, key=lambda a: a.requested_at, reverse=True)

    async def approve(
        self,
        approval_id: UUID,
        user_id: str,
        note: str | None = None,
    ) -> PendingApproval:
        """Approve a pending request.

        Args:
            approval_id: UUID of the approval to approve.
            user_id: Identifier of the approver.
            note: Optional approval note.

        Returns:
            Updated PendingApproval.

        Raises:
            ValueError: If approval not found or not pending.
        """
        approval = await self.get_approval(approval_id)
        if not approval:
            msg = f"Approval not found: {approval_id}"
            raise ValueError(msg)

        if not approval.is_pending:
            msg = f"Approval is not pending: {approval.status}"
            raise ValueError(msg)

        if approval.is_expired:
            approval.status = ApprovalStatus.EXPIRED
            msg = "Approval has expired"
            raise ValueError(msg)

        approval.status = ApprovalStatus.APPROVED
        approval.reviewed_by = user_id
        approval.reviewed_at = datetime.now(UTC)
        approval.review_note = note

        logger.info(
            "Approval granted",
            approval_id=str(approval_id),
            action=approval.action.value,
            approved_by=user_id,
        )

        return approval

    async def reject(
        self,
        approval_id: UUID,
        user_id: str,
        note: str | None = None,
    ) -> PendingApproval:
        """Reject a pending request.

        Args:
            approval_id: UUID of the approval to reject.
            user_id: Identifier of the reviewer.
            note: Optional rejection reason.

        Returns:
            Updated PendingApproval.

        Raises:
            ValueError: If approval not found or not pending.
        """
        approval = await self.get_approval(approval_id)
        if not approval:
            msg = f"Approval not found: {approval_id}"
            raise ValueError(msg)

        if not approval.is_pending:
            msg = f"Approval is not pending: {approval.status}"
            raise ValueError(msg)

        approval.status = ApprovalStatus.REJECTED
        approval.reviewed_by = user_id
        approval.reviewed_at = datetime.now(UTC)
        approval.review_note = note

        logger.info(
            "Approval rejected",
            approval_id=str(approval_id),
            action=approval.action.value,
            rejected_by=user_id,
        )

        return approval

    async def cancel(
        self,
        approval_id: UUID,
        user_id: str,
    ) -> PendingApproval:
        """Cancel a pending request.

        Args:
            approval_id: UUID of the approval to cancel.
            user_id: Identifier of who is cancelling.

        Returns:
            Updated PendingApproval.

        Raises:
            ValueError: If approval not found or not pending.
        """
        approval = await self.get_approval(approval_id)
        if not approval:
            msg = f"Approval not found: {approval_id}"
            raise ValueError(msg)

        if not approval.is_pending:
            msg = f"Approval is not pending: {approval.status}"
            raise ValueError(msg)

        approval.status = ApprovalStatus.CANCELLED
        approval.reviewed_by = user_id
        approval.reviewed_at = datetime.now(UTC)

        logger.info(
            "Approval cancelled",
            approval_id=str(approval_id),
            cancelled_by=user_id,
        )

        return approval

    async def _check_expirations(self) -> int:
        """Check and update expired approvals.

        Returns:
            Number of approvals marked as expired.
        """
        count = 0
        for approval in self._pending.values():
            if approval.is_pending and approval.is_expired:
                approval.status = ApprovalStatus.EXPIRED
                count += 1

        if count > 0:
            logger.info("Expired approvals", count=count)

        return count

    async def get_stats(self) -> dict[str, int]:
        """Get approval workflow statistics.

        Returns:
            Dictionary with status counts.
        """
        await self._check_expirations()

        stats: dict[str, int] = {
            "pending": 0,
            "approved": 0,
            "rejected": 0,
            "expired": 0,
            "cancelled": 0,
        }

        for approval in self._pending.values():
            stats[approval.status.value] = stats.get(approval.status.value, 0) + 1

        return stats
