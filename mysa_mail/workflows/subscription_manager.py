"""Durable subscription management workflow.

This module manages email subscription cards (newsletters, marketing
emails, automated notifications). State is persisted to the
``subscription_cards`` table so cards survive process restarts —
the previous in-memory ``self._cards`` dict silently dropped every
card whenever the server bounced.

The ``unsubscribe`` action, which has external-side-effect potential
(clicking a List-Unsubscribe URL), will be routed through the honker
engine's transactional outbox pattern so that retries are safe and
restarts mid-flight resume cleanly.

Example:
    >>> manager = SubscriptionManager()
    >>> card = await manager.track_subscription(message, signals)
    >>> await manager.keep_subscription(card.id)
"""

from typing import Any
from uuid import UUID

from sqlalchemy import select

from mysa_mail.models.classification import SignalMatch
from mysa_mail.models.email import EmailMessage
from mysa_mail.models.subscription import (
    SubscriptionCard,
    SubscriptionFrequency,
    SubscriptionStatus,
    SubscriptionSummary,
)
from mysa_mail.storage.database import SubscriptionCardDB, get_session
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


# =============================================================================
# Helpers
# =============================================================================


def _record_to_model(rec: SubscriptionCardDB) -> SubscriptionCard:
    """Reconstruct a ``SubscriptionCard`` from a DB row.

    Prefers the ``payload`` JSON blob (full Pydantic model) when present,
    falling back to the indexed columns for backwards-compatibility with
    rows written before the ``payload`` column existed.
    """
    if rec.payload:
        return SubscriptionCard.model_validate(rec.payload)

    # Fallback: synthesize from indexed columns. Only fires for rows
    # written before the JSON-payload migration.
    return SubscriptionCard(
        id=UUID(rec.id),
        sender_domain=rec.sender_domain,
        sender_email=rec.sender_email,
        display_name=rec.display_name,
        description=rec.description,
        status=SubscriptionStatus(rec.status),
        frequency=SubscriptionFrequency(rec.frequency),
        message_count=rec.message_count,
        unread_count=rec.unread_count,
        engagement_score=rec.engagement_score,
        first_seen_at=rec.first_seen_at,
        last_seen_at=rec.last_seen_at,
        last_opened_at=rec.last_opened_at,
        status_changed_at=rec.status_changed_at,
        unsubscribe_link=rec.unsubscribe_link,
        sample_subjects=rec.sample_subjects or [],
        tags=rec.tags or [],
    )


def _model_to_record_kwargs(card: SubscriptionCard) -> dict[str, Any]:
    """Serialize a ``SubscriptionCard`` into kwargs for ``SubscriptionCardDB``.

    Keeps indexed projections in sync with the JSON payload so filter
    queries (by status, sender_email, etc.) stay correct.
    """
    # `mode="json"` ensures UUIDs / datetimes / enums become primitives
    # safe for the JSON column.
    payload = card.model_dump(mode="json")
    return {
        "id": str(card.id),
        "sender_domain": card.sender_domain,
        "sender_email": card.sender_email,
        "display_name": card.display_name,
        "description": card.description,
        "status": card.status.value,
        "frequency": card.frequency.value,
        "message_count": card.message_count,
        "unread_count": card.unread_count,
        "engagement_score": card.engagement_score,
        "first_seen_at": card.first_seen_at,
        "last_seen_at": card.last_seen_at,
        "last_opened_at": card.last_opened_at,
        "status_changed_at": card.status_changed_at,
        "unsubscribe_link": card.unsubscribe_link or card.unsubscribe_url,
        "sample_subjects": list(card.sample_subjects),
        "tags": list(card.tags),
        "payload": payload,
    }


async def _upsert_card(card: SubscriptionCard) -> None:
    """Insert or update a card row, keeping projections + payload in sync."""
    kwargs = _model_to_record_kwargs(card)
    async with get_session() as session:
        existing = await session.get(SubscriptionCardDB, kwargs["id"])
        if existing is None:
            session.add(SubscriptionCardDB(**kwargs))
            return
        for key, value in kwargs.items():
            setattr(existing, key, value)


# =============================================================================
# Manager
# =============================================================================


class SubscriptionManager:
    """Manages email subscription tracking and decisions.

    State lives in the ``subscription_cards`` table; instances are
    stateless and interchangeable. The constructor is preserved for
    backwards-compatibility with existing DI wiring.
    """

    def __init__(self) -> None:
        """Initialize subscription manager (stateless — DB-backed)."""

    # ---------------------------------------------------------------------
    # Reads
    # ---------------------------------------------------------------------

    async def get_card(self, card_id: UUID) -> SubscriptionCard | None:
        """Get a subscription card by ID."""
        async with get_session() as session:
            rec = await session.get(SubscriptionCardDB, str(card_id))
            return _record_to_model(rec) if rec else None

    async def get_card_by_sender(self, sender_email: str) -> SubscriptionCard | None:
        """Get a subscription card by sender email (case-insensitive)."""
        normalized = sender_email.lower()
        async with get_session() as session:
            stmt = select(SubscriptionCardDB).where(
                SubscriptionCardDB.sender_email == normalized
            )
            result = await session.execute(stmt)
            rec = result.scalar_one_or_none()
            return _record_to_model(rec) if rec else None

    async def get_all_cards(
        self,
        status: SubscriptionStatus | None = None,
    ) -> list[SubscriptionCard]:
        """Get all subscription cards, optionally filtered by status."""
        async with get_session() as session:
            stmt = select(SubscriptionCardDB)
            if status is not None:
                stmt = stmt.where(SubscriptionCardDB.status == status.value)
            stmt = stmt.order_by(SubscriptionCardDB.last_seen_at.desc())
            result = await session.execute(stmt)
            return [_record_to_model(r) for r in result.scalars().all()]

    async def get_pending_review(self) -> list[SubscriptionCard]:
        """Get subscriptions pending review."""
        return await self.get_all_cards(status=SubscriptionStatus.PENDING_REVIEW)

    async def get_low_engagement(self, threshold: float = 20.0) -> list[SubscriptionCard]:
        """Get subscriptions with low engagement (score < threshold)."""
        cards = await self.get_all_cards()
        return [c for c in cards if c.engagement_score < threshold]

    # ---------------------------------------------------------------------
    # Writes
    # ---------------------------------------------------------------------

    async def track_subscription(
        self,
        message: EmailMessage,
        signals: list[SignalMatch],
    ) -> SubscriptionCard:
        """Track a new subscription or update existing one."""
        if not message.from_address:
            msg = "Cannot track subscription without sender"
            raise ValueError(msg)

        sender_email = message.from_address.email
        existing = await self.get_card_by_sender(sender_email)

        if existing is not None:
            updated = existing.with_new_message(message.subject)
            await _upsert_card(updated)
            logger.debug(
                "Updated subscription card",
                card_id=str(updated.id),
                sender=sender_email,
                message_count=updated.message_count,
            )
            return updated

        # New card
        unsubscribe_link: str | None = None
        for signal in signals:
            if "unsubscribe" in signal.metadata:
                unsubscribe_link = signal.metadata["unsubscribe"]
                break

        card = SubscriptionCard(
            sender_domain=message.sender_domain or "",
            sender_email=sender_email,
            display_name=message.from_address.name or "",
            status=SubscriptionStatus.PENDING_REVIEW,
            message_count=1,
            unread_count=0 if message.is_read else 1,
            first_seen_at=message.received_at,
            last_seen_at=message.received_at,
            sample_subjects=[message.subject] if message.subject else [],
            unsubscribe_link=unsubscribe_link,
        )

        await _upsert_card(card)

        logger.info(
            "Created subscription card",
            card_id=str(card.id),
            sender=sender_email,
            display_name=card.display_name,
        )
        return card

    async def keep_subscription(self, card_id: UUID) -> SubscriptionCard:
        """Mark a subscription as kept."""
        return await self._transition(card_id, SubscriptionStatus.KEPT, "Subscription kept")

    async def unsubscribe(self, card_id: UUID) -> SubscriptionCard:
        """Mark a subscription for unsubscribe.

        Note: this only updates the local status. The actual
        click-list-unsubscribe HTTP call lives in the unsubscribe
        workflow (Phase 3.5 — TODO: wire to ``services/email_service``).
        Decoupling status from side-effect keeps this method
        idempotent and free of network errors.
        """
        return await self._transition(
            card_id, SubscriptionStatus.UNSUBSCRIBED, "Subscription unsubscribed"
        )

    async def block_sender(self, card_id: UUID) -> SubscriptionCard:
        """Block a subscription sender."""
        return await self._transition(
            card_id, SubscriptionStatus.BLOCKED, "Subscription blocked"
        )

    async def update_frequency(
        self,
        card_id: UUID,
        frequency: SubscriptionFrequency,
    ) -> SubscriptionCard:
        """Update the detected frequency of a subscription."""
        async with get_session() as session:
            rec = await session.get(SubscriptionCardDB, str(card_id))
            if rec is None:
                msg = f"Subscription card not found: {card_id}"
                raise ValueError(msg)
            current = _record_to_model(rec)
            updated = current.model_copy(update={"frequency": frequency})

        await _upsert_card(updated)
        return updated

    async def _transition(
        self,
        card_id: UUID,
        new_status: SubscriptionStatus,
        log_message: str,
    ) -> SubscriptionCard:
        """Shared status-transition primitive for keep/unsubscribe/block.

        Single source of truth for the state-change pattern — DRY win
        over three near-identical methods on the previous implementation.
        """
        async with get_session() as session:
            rec = await session.get(SubscriptionCardDB, str(card_id))
            if rec is None:
                msg = f"Subscription card not found: {card_id}"
                raise ValueError(msg)
            current = _record_to_model(rec)

        updated = current.with_updated_status(new_status)
        await _upsert_card(updated)

        logger.info(
            log_message,
            card_id=str(card_id),
            sender=updated.sender_email,
        )
        return updated

    # ---------------------------------------------------------------------
    # Aggregates
    # ---------------------------------------------------------------------

    async def get_summary(self) -> SubscriptionSummary:
        """Get summary statistics for all subscriptions."""
        cards = await self.get_all_cards()
        return SubscriptionSummary.from_cards(cards)
