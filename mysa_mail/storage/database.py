"""SQLAlchemy async database setup and models.

This module provides the database layer using SQLAlchemy async with
support for SQLite (development) and PostgreSQL (production).

Example:
    >>> from mysa_mail.storage.database import init_db, get_session
    >>> await init_db()
    >>> async with get_session() as session:
    ...     result = await session.execute(select(InboxIndex))
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from mysa_mail.config import get_settings
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class Base(DeclarativeBase):
    """SQLAlchemy declarative base class."""

    pass


# Global engine and session factory
_engine: Any = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


class InboxIndex(Base):
    """Index of processed inbox messages.

    Tracks processed messages to avoid reprocessing and stores
    classification results for quick lookup.

    Attributes:
        id: Primary key (UUID as string).
        message_id: Microsoft Graph message ID.
        conversation_id: Conversation thread ID.
        subject: Email subject line.
        sender_email: Sender email address.
        sender_domain: Sender domain.
        storage_bucket: Assigned storage bucket.
        action_buckets: Assigned action buckets (JSON array).
        reason_codes: Classification reason codes (JSON array).
        confidence: Classification confidence score.
        requires_approval: Whether approval is needed.
        processed_at: When the message was processed.
        received_at: When the email was received.
        is_read: Whether the email has been read.
        extra_data: Additional metadata (JSON).
    """

    __tablename__ = "inbox_index"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    message_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    conversation_id: Mapped[str | None] = mapped_column(String(255), index=True)

    subject: Mapped[str] = mapped_column(Text, default="")
    sender_email: Mapped[str | None] = mapped_column(String(255), index=True)
    sender_domain: Mapped[str | None] = mapped_column(String(255), index=True)

    storage_bucket: Mapped[str] = mapped_column(String(50), index=True)
    action_buckets: Mapped[list[str]] = mapped_column(JSON, default=list)
    reason_codes: Mapped[list[str]] = mapped_column(JSON, default=list)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=False)

    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)

    extra_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class RuleDB(Base):
    """Persisted classification rules.

    Attributes:
        id: Primary key (UUID as string).
        name: Rule name.
        description: Rule description.
        conditions: Rule conditions (JSON).
        action: Rule action (JSON).
        target_bucket: Shortcut target bucket.
        priority: Evaluation priority.
        enabled: Whether rule is active.
        stop_processing: Stop on match flag.
        match_count: Number of times matched.
        created_at: Creation timestamp.
        updated_at: Last update timestamp.
    """

    __tablename__ = "rules"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")

    conditions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    action: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    target_bucket: Mapped[str | None] = mapped_column(String(50))

    priority: Mapped[int] = mapped_column(Integer, default=100)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    stop_processing: Mapped[bool] = mapped_column(Boolean, default=True)
    match_count: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class SubscriptionCardDB(Base):
    """Persisted subscription cards.

    Attributes:
        id: Primary key (UUID as string).
        sender_domain: Sender domain.
        sender_email: Sender email address.
        display_name: Display name for subscription.
        description: Description.
        status: Subscription status.
        frequency: Email frequency.
        message_count: Total messages received.
        unread_count: Unread message count.
        engagement_score: Engagement metric.
        first_seen_at: First email timestamp.
        last_seen_at: Last email timestamp.
        last_opened_at: Last opened timestamp.
        status_changed_at: Status change timestamp.
        unsubscribe_link: Detected unsubscribe URL.
        sample_subjects: Sample subject lines (JSON array).
        tags: User tags (JSON array).
    """

    __tablename__ = "subscription_cards"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    sender_domain: Mapped[str] = mapped_column(String(255), index=True)
    sender_email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(255), default="")
    description: Mapped[str] = mapped_column(Text, default="")

    status: Mapped[str] = mapped_column(String(50), default="pending_review", index=True)
    frequency: Mapped[str] = mapped_column(String(50), default="unknown")

    message_count: Mapped[int] = mapped_column(Integer, default=0)
    unread_count: Mapped[int] = mapped_column(Integer, default=0)
    engagement_score: Mapped[float] = mapped_column(Float, default=0.0)

    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    last_opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status_changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    unsubscribe_link: Mapped[str | None] = mapped_column(Text)
    sample_subjects: Mapped[list[str]] = mapped_column(JSON, default=list)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)

    # Full SubscriptionCard Pydantic model serialized to JSON.
    # The columns above are kept as indexed projections for filter/sort
    # queries; this blob is the source of truth for the rest of the model
    # (suggested_action, list_id, unsubscribe_url, risk fields, etc.) so
    # we don't have to chase a column-per-field migration treadmill.
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class PendingApprovalDB(Base):
    """Persisted pending approvals.

    Attributes:
        id: Primary key (UUID as string).
        action: Action type.
        target_id: Target item ID.
        target_description: Human-readable description.
        details: Action-specific details (JSON).
        status: Approval status.
        requested_at: Request timestamp.
        expires_at: Expiration timestamp.
        requested_by: Requester ID.
        reviewed_by: Reviewer ID.
        reviewed_at: Review timestamp.
        review_note: Review note.
    """

    __tablename__ = "pending_approvals"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    action: Mapped[str] = mapped_column(String(50))
    target_id: Mapped[str] = mapped_column(String(255))
    target_description: Mapped[str] = mapped_column(Text, default="")
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    status: Mapped[str] = mapped_column(String(50), default="pending", index=True)

    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    requested_by: Mapped[str | None] = mapped_column(String(255))
    reviewed_by: Mapped[str | None] = mapped_column(String(255))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    review_note: Mapped[str | None] = mapped_column(Text)


class BriefingRunDB(Base):
    """Persisted personal-intelligence briefing run.

    Stores the canonical JSON payload plus indexed projections used to fetch
    latest/current briefings without regenerating every request.
    """

    __tablename__ = "briefing_runs"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    idempotency_key: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    user_id: Mapped[str] = mapped_column(String(255), index=True)
    briefing_date: Mapped[str] = mapped_column(String(10), index=True)
    slot: Mapped[str] = mapped_column(String(20), index=True)
    title: Mapped[str] = mapped_column(String(255), default="")
    item_count: Mapped[int] = mapped_column(Integer, default=0)
    warning_count: Mapped[int] = mapped_column(Integer, default=0)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    html_path: Mapped[str | None] = mapped_column(Text)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    persisted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class ChangeLogDB(Base):
    """Transactional outbox — append-only audit trail for destructive ops.

    Every Graph/GMail/Apple destructive operation MUST write a row here
    and enqueue the side-effect job in the same SQLite transaction.
    The row transitions: ``pending → applied | failed``.

    See mysa_mail/engine/outbox.py for the write primitive.
    See HONKER_ARCHITECTURE_IMPL.md §4 for the full contract.
    """

    __tablename__ = "change_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    action: Mapped[str] = mapped_column(String(100), index=True)
    target_id: Mapped[str] = mapped_column(String(255), index=True)
    actor: Mapped[str] = mapped_column(String(255), default="")
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    idempotency_key: Mapped[str] = mapped_column(String(512), default="", index=True)
    error: Mapped[str | None] = mapped_column(Text, default=None)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuditLog(Base):
    """Audit log for tracking all operations.

    Attributes:
        id: Primary key (auto-incrementing).
        timestamp: When the operation occurred.
        action: Action performed.
        entity_type: Type of entity affected.
        entity_id: ID of the affected entity.
        user_id: User who performed the action.
        details: Operation details (JSON).
        result: Operation result (success/failure).
    """

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )
    action: Mapped[str] = mapped_column(String(100), index=True)
    entity_type: Mapped[str] = mapped_column(String(50), index=True)
    entity_id: Mapped[str | None] = mapped_column(String(255))
    user_id: Mapped[str | None] = mapped_column(String(255))
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    result: Mapped[str] = mapped_column(String(50), default="success")


async def init_db() -> None:
    """Initialize the database.

    Creates all tables if they don't exist.
    """
    global _engine, _session_factory

    settings = get_settings()
    _engine = create_async_engine(
        settings.database_url,
        echo=settings.log_level == "DEBUG",
    )

    _session_factory = async_sessionmaker(
        _engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("Database initialized", url=settings.database_url.split("://")[0])


async def close_db() -> None:
    """Close database connections AND clear the module-level globals.

    Previously this only disposed the engine but left the global
    references intact. That meant ``_engine`` and ``_session_factory``
    continued to point to disposed objects, so subsequent code paths
    that read the globals directly (instead of going through
    ``init_db()``) would operate on dead resources. In a test suite
    that mixes ``:memory:`` and file-based DB URLs across fixtures,
    this manifested as pytest-asyncio state-leak: tests that ran
    standalone passed, but failed under full-suite ordering with
    ``OperationalError: unable to open database file``.

    Closes the round-3 verdict's deferred-to-P3 ``test_engine_outbox.py``
    state-leak (and the cascading ``test_api_subscriptions`` failure).

    Idempotent: safe to call when the engine is already None.
    """
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
        logger.info("Database connections closed")
    _engine = None
    _session_factory = None


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Get an async database session.

    Yields:
        AsyncSession for database operations.

    Raises:
        RuntimeError: If database not initialized.
    """
    if _session_factory is None:
        msg = "Database not initialized. Call init_db() first."
        raise RuntimeError(msg)

    async with _session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def log_audit(
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    user_id: str | None = None,
    details: dict[str, Any] | None = None,
    result: str = "success",
) -> None:
    """Write an entry to the audit log.

    Args:
        action: Action that was performed.
        entity_type: Type of entity affected.
        entity_id: ID of affected entity.
        user_id: User who performed the action.
        details: Additional details.
        result: Operation result.
    """
    settings = get_settings()
    if not settings.audit_logging:
        return

    async with get_session() as session:
        entry = AuditLog(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            user_id=user_id,
            details=details or {},
            result=result,
        )
        session.add(entry)

    logger.debug(
        "Audit log entry",
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
    )
