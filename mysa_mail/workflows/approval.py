"""Durable approval workflow for email operations.

This module provides the approval workflow system for actions that
require human confirmation before execution. State is persisted to
the ``pending_approvals`` table so that approvals survive process
restarts. Expiration is handled by a DBOS workflow that durably
sleeps until the expiration timestamp and then atomically marks the
approval as expired (only if it is still pending).

When DBOS is unavailable (e.g. local dev without Postgres, or in unit
tests), the expiry workflow is silently skipped and expiration is
detected lazily at read time. This keeps test suites that do not
launch DBOS working unchanged.

Phase 2 of ``DBOS_MIGRATION_PLAN.md``: replaces the previous
in-memory ``self._pending: dict[UUID, PendingApproval]`` storage,
which silently dropped every pending approval on restart.

Example:
    >>> workflow = ApprovalWorkflow()
    >>> pending = await workflow.create_approval(
    ...     action=ApprovalAction.UNSUBSCRIBE,
    ...     target_id=str(subscription_id),
    ... )
    >>> await workflow.approve(pending.id, user_id="user@example.com")
"""

from datetime import UTC, datetime, timedelta
from enum import StrEnum, auto
from typing import Any
from uuid import UUID, uuid4

from dbos import DBOS
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from mysa_mail.storage.database import PendingApprovalDB, get_session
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
        return datetime.now(UTC) > _ensure_utc(self.expires_at)


# =============================================================================
# Helpers
# =============================================================================


def _ensure_utc(dt: datetime) -> datetime:
    """Return ``dt`` as a UTC-aware datetime.

    SQLite via aiosqlite frequently returns timezone-naive datetimes even
    when the column is declared with ``DateTime(timezone=True)``. Treating
    them as UTC is correct because we always *write* UTC-aware values.
    """
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def _record_to_model(rec: PendingApprovalDB) -> PendingApproval:
    """Convert a SQLAlchemy row to the Pydantic ``PendingApproval`` model."""
    return PendingApproval(
        id=UUID(rec.id),
        action=ApprovalAction(rec.action),
        target_id=rec.target_id,
        target_description=rec.target_description,
        details=rec.details or {},
        status=ApprovalStatus(rec.status),
        requested_at=_ensure_utc(rec.requested_at),
        expires_at=_ensure_utc(rec.expires_at),
        requested_by=rec.requested_by,
        reviewed_by=rec.reviewed_by,
        reviewed_at=_ensure_utc(rec.reviewed_at) if rec.reviewed_at else None,
        review_note=rec.review_note,
    )


# =============================================================================
# Durable expiry workflow (module-level so DBOS registers it cleanly)
# =============================================================================


@DBOS.workflow()
async def _approval_expiry_watcher(approval_id: str, expires_at_iso: str) -> None:
    """Durably sleep until ``expires_at_iso``, then mark expired if pending.

    Survives process restarts: DBOS resumes paused sleep workflows on
    relaunch, so the eventual expiration always fires even if the server
    has been bounced multiple times in between.

    The mark-expired step is a no-op if the approval has already been
    approved/rejected/cancelled by a human in the meantime.
    """
    expires_at = _ensure_utc(datetime.fromisoformat(expires_at_iso))
    seconds_remaining = (expires_at - datetime.now(UTC)).total_seconds()
    if seconds_remaining > 0:
        await DBOS.sleep(seconds_remaining)
    await _mark_expired_if_pending(approval_id)


async def _mark_expired_if_pending(approval_id: str) -> None:
    """Mark the approval expired iff it is still pending.

    Wrapped in its own session so it can be reused by both the durable
    expiry watcher and the lazy read-time expiry sweep.
    """
    async with get_session() as session:
        rec = await session.get(PendingApprovalDB, approval_id)
        if rec is None:
            return
        if rec.status == ApprovalStatus.PENDING.value:
            rec.status = ApprovalStatus.EXPIRED.value
            logger.info("Approval expired", approval_id=approval_id)


def _maybe_start_expiry_watcher(approval: PendingApproval) -> None:
    """Best-effort start of the durable expiry workflow.

    Falls back to lazy expiry checks on read if DBOS isn't running
    (e.g. local SQLite dev, unit tests). We never let a missing DBOS
    runtime break creation of approvals — durability degrades gracefully.
    """
    try:
        DBOS.start_workflow(
            _approval_expiry_watcher,
            str(approval.id),
            approval.expires_at.isoformat(),
        )
    except Exception as exc:  # noqa: BLE001 — broad on purpose, logged below
        # Common case: DBOS.launch() never ran (dev/test). Log at debug
        # so production misconfigurations still surface via the
        # expiry-watcher-not-firing symptom rather than spamming logs.
        logger.debug(
            "Skipping DBOS expiry watcher; lazy expiry will handle it",
            approval_id=str(approval.id),
            error=type(exc).__name__,
        )


# =============================================================================
# Workflow class
# =============================================================================


class ApprovalWorkflow:
    """Manages approval workflow for sensitive actions.

    State is persisted to the ``pending_approvals`` table; this class is
    therefore *stateless* — multiple instances are fine and the public
    API is unchanged from the previous in-memory implementation.
    """

    def __init__(self) -> None:
        """Initialize approval workflow.

        No instance state — all reads/writes hit the database. The
        constructor is kept for backwards-compatibility with existing
        dependency-injection wiring in ``mysa_mail/api/deps.py``.
        """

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

        Persists to the database and (best-effort) starts a durable DBOS
        workflow that will mark the approval expired at ``expires_at``.
        """
        approval = PendingApproval(
            action=action,
            target_id=target_id,
            target_description=target_description,
            details=details or {},
            requested_by=requested_by,
            expires_at=datetime.now(UTC) + timedelta(days=expires_in_days),
        )

        async with get_session() as session:
            session.add(
                PendingApprovalDB(
                    id=str(approval.id),
                    action=approval.action.value,
                    target_id=approval.target_id,
                    target_description=approval.target_description,
                    details=approval.details,
                    status=approval.status.value,
                    requested_at=approval.requested_at,
                    expires_at=approval.expires_at,
                    requested_by=approval.requested_by,
                )
            )

        _maybe_start_expiry_watcher(approval)

        logger.info(
            "Created approval request",
            approval_id=str(approval.id),
            action=action.value,
            target=target_id,
        )

        return approval

    async def get_approval(self, approval_id: UUID) -> PendingApproval | None:
        """Get an approval by ID.

        Performs a lazy expiry check: if the row is still ``PENDING`` but
        past its ``expires_at``, the row is updated to ``EXPIRED`` before
        being returned. This is the safety net for environments where the
        DBOS expiry watcher did not run.
        """
        async with get_session() as session:
            rec = await session.get(PendingApprovalDB, str(approval_id))
            if rec is None:
                return None

            if (
                rec.status == ApprovalStatus.PENDING.value
                and datetime.now(UTC) > _ensure_utc(rec.expires_at)
            ):
                rec.status = ApprovalStatus.EXPIRED.value

            return _record_to_model(rec)

    async def get_pending_approvals(
        self,
        action: ApprovalAction | None = None,
    ) -> list[PendingApproval]:
        """Get all pending approval requests.

        Args:
            action: Optional filter by action type.

        Returns:
            List of pending approvals, newest first.
        """
        now = datetime.now(UTC)

        async with get_session() as session:
            stmt = select(PendingApprovalDB).where(
                PendingApprovalDB.status == ApprovalStatus.PENDING.value
            )
            if action is not None:
                stmt = stmt.where(PendingApprovalDB.action == action.value)
            stmt = stmt.order_by(PendingApprovalDB.requested_at.desc())

            result = await session.execute(stmt)
            rows: list[PendingApproval] = []
            for rec in result.scalars().all():
                # Lazy expiry sweep — keeps reads consistent even when
                # the durable watcher hasn't fired.
                if now > _ensure_utc(rec.expires_at):
                    rec.status = ApprovalStatus.EXPIRED.value
                    continue
                rows.append(_record_to_model(rec))
            return rows

    async def approve(
        self,
        approval_id: UUID,
        user_id: str,
        note: str | None = None,
    ) -> PendingApproval:
        """Approve a pending request."""
        return await self._review(
            approval_id, user_id, note, target_status=ApprovalStatus.APPROVED
        )

    async def reject(
        self,
        approval_id: UUID,
        user_id: str,
        note: str | None = None,
    ) -> PendingApproval:
        """Reject a pending request."""
        return await self._review(
            approval_id, user_id, note, target_status=ApprovalStatus.REJECTED
        )

    async def cancel(
        self,
        approval_id: UUID,
        user_id: str,
    ) -> PendingApproval:
        """Cancel a pending request."""
        return await self._review(
            approval_id, user_id, note=None, target_status=ApprovalStatus.CANCELLED
        )

    async def _review(
        self,
        approval_id: UUID,
        user_id: str,
        note: str | None,
        target_status: ApprovalStatus,
    ) -> PendingApproval:
        """Shared state-transition for approve/reject/cancel.

        Single source of truth for the review state machine — DRY win
        over three near-identical methods on the previous implementation.
        """
        async with get_session() as session:
            rec = await session.get(PendingApprovalDB, str(approval_id))
            if rec is None:
                msg = f"Approval not found: {approval_id}"
                raise ValueError(msg)

            if rec.status != ApprovalStatus.PENDING.value:
                msg = f"Approval is not pending: {rec.status}"
                raise ValueError(msg)

            now = datetime.now(UTC)
            if now > _ensure_utc(rec.expires_at):
                rec.status = ApprovalStatus.EXPIRED.value
                msg = "Approval has expired"
                raise ValueError(msg)

            rec.status = target_status.value
            rec.reviewed_by = user_id
            rec.reviewed_at = now
            if note is not None:
                rec.review_note = note

            logger.info(
                "Approval reviewed",
                approval_id=str(approval_id),
                action=rec.action,
                new_status=target_status.value,
                reviewed_by=user_id,
            )

            return _record_to_model(rec)

    async def get_stats(self) -> dict[str, int]:
        """Get approval workflow statistics.

        Returns:
            Dictionary with counts keyed by status value.
        """
        # Run a lazy expiry sweep first so stats reflect reality
        await self._sweep_expirations()

        stats: dict[str, int] = {status.value: 0 for status in ApprovalStatus}

        async with get_session() as session:
            result = await session.execute(select(PendingApprovalDB))
            for rec in result.scalars().all():
                stats[rec.status] = stats.get(rec.status, 0) + 1

        return stats

    async def _sweep_expirations(self) -> int:
        """Bulk-mark any past-due pending approvals as expired.

        Returns:
            Number of rows transitioned to EXPIRED.
        """
        now = datetime.now(UTC)
        count = 0
        async with get_session() as session:
            stmt = select(PendingApprovalDB).where(
                PendingApprovalDB.status == ApprovalStatus.PENDING.value
            )
            result = await session.execute(stmt)
            for rec in result.scalars().all():
                if now > _ensure_utc(rec.expires_at):
                    rec.status = ApprovalStatus.EXPIRED.value
                    count += 1

        if count > 0:
            logger.info("Expired approvals (lazy sweep)", count=count)
        return count
