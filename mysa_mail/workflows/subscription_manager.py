"""Subscription management workflow.

This module provides workflows for tracking, reviewing, and managing
email subscriptions including newsletters and marketing emails.

Example:
    >>> manager = SubscriptionManager()
    >>> card = await manager.track_subscription(message, signals)
    >>> await manager.keep_subscription(card.id)
"""

from datetime import UTC, datetime
from uuid import UUID

from mysa_mail.models.classification import SignalMatch
from mysa_mail.models.email import EmailMessage
from mysa_mail.models.subscription import (
    SubscriptionCard,
    SubscriptionFrequency,
    SubscriptionStatus,
    SubscriptionSummary,
)
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class SubscriptionManager:
    """Manages email subscription tracking and decisions.

    Handles the lifecycle of subscription cards including creation,
    updates, and status changes based on user decisions.

    Attributes:
        _cards: In-memory storage of subscription cards.
    """

    def __init__(self) -> None:
        """Initialize subscription manager."""
        # In production, this would use the database
        self._cards: dict[UUID, SubscriptionCard] = {}
        self._cards_by_sender: dict[str, UUID] = {}

    async def get_card(self, card_id: UUID) -> SubscriptionCard | None:
        """Get a subscription card by ID.

        Args:
            card_id: UUID of the card to retrieve.

        Returns:
            SubscriptionCard or None if not found.
        """
        return self._cards.get(card_id)

    async def get_card_by_sender(self, sender_email: str) -> SubscriptionCard | None:
        """Get a subscription card by sender email.

        Args:
            sender_email: Sender email address.

        Returns:
            SubscriptionCard or None if not found.
        """
        card_id = self._cards_by_sender.get(sender_email.lower())
        if card_id:
            return self._cards.get(card_id)
        return None

    async def get_all_cards(
        self,
        status: SubscriptionStatus | None = None,
    ) -> list[SubscriptionCard]:
        """Get all subscription cards, optionally filtered by status.

        Args:
            status: Optional status filter.

        Returns:
            List of matching subscription cards.
        """
        cards = list(self._cards.values())
        if status:
            cards = [c for c in cards if c.status == status]
        return sorted(cards, key=lambda c: c.last_seen_at, reverse=True)

    async def track_subscription(
        self,
        message: EmailMessage,
        signals: list[SignalMatch],
    ) -> SubscriptionCard:
        """Track a new subscription or update existing.

        Creates a new subscription card if this is a new sender,
        or updates the existing card with new message data.

        Args:
            message: Email message identified as subscription.
            signals: Subscription signals detected.

        Returns:
            Created or updated SubscriptionCard.
        """
        if not message.from_address:
            msg = "Cannot track subscription without sender"
            raise ValueError(msg)

        sender_email = message.from_address.email
        existing = await self.get_card_by_sender(sender_email)

        if existing:
            # Update existing card
            updated = existing.with_new_message(message.subject)
            self._cards[updated.id] = updated
            logger.debug(
                "Updated subscription card",
                card_id=str(updated.id),
                sender=sender_email,
                message_count=updated.message_count,
            )
            return updated

        # Create new card
        card = SubscriptionCard(
            sender_domain=message.sender_domain or "",
            sender_email=sender_email,
            display_name=message.from_address.name or "",
            status=SubscriptionStatus.PENDING_REVIEW,
            message_count=1,
            unread_count=1 if not message.is_read else 0,
            first_seen_at=message.received_at,
            last_seen_at=message.received_at,
            sample_subjects=[message.subject] if message.subject else [],
        )

        # Extract unsubscribe link from signals if available
        for signal in signals:
            if "unsubscribe" in signal.metadata:
                card = card.model_copy(
                    update={"unsubscribe_link": signal.metadata["unsubscribe"]}
                )
                break

        self._cards[card.id] = card
        self._cards_by_sender[sender_email.lower()] = card.id

        logger.info(
            "Created subscription card",
            card_id=str(card.id),
            sender=sender_email,
            display_name=card.display_name,
        )

        return card

    async def keep_subscription(self, card_id: UUID) -> SubscriptionCard:
        """Mark a subscription as kept.

        Args:
            card_id: ID of card to update.

        Returns:
            Updated SubscriptionCard.

        Raises:
            ValueError: If card not found.
        """
        card = await self.get_card(card_id)
        if not card:
            msg = f"Subscription card not found: {card_id}"
            raise ValueError(msg)

        updated = card.with_updated_status(SubscriptionStatus.KEPT)
        self._cards[card_id] = updated

        logger.info(
            "Subscription kept",
            card_id=str(card_id),
            sender=card.sender_email,
        )

        return updated

    async def unsubscribe(self, card_id: UUID) -> SubscriptionCard:
        """Mark a subscription for unsubscribe.

        Note: This only marks the status. Actual unsubscribe action
        requires clicking the unsubscribe link or using List-Unsubscribe.

        Args:
            card_id: ID of card to update.

        Returns:
            Updated SubscriptionCard.

        Raises:
            ValueError: If card not found.
        """
        card = await self.get_card(card_id)
        if not card:
            msg = f"Subscription card not found: {card_id}"
            raise ValueError(msg)

        updated = card.with_updated_status(SubscriptionStatus.UNSUBSCRIBED)
        self._cards[card_id] = updated

        logger.info(
            "Subscription unsubscribed",
            card_id=str(card_id),
            sender=card.sender_email,
            unsubscribe_link=card.unsubscribe_link,
        )

        return updated

    async def block_sender(self, card_id: UUID) -> SubscriptionCard:
        """Block a subscription sender.

        Args:
            card_id: ID of card to update.

        Returns:
            Updated SubscriptionCard.

        Raises:
            ValueError: If card not found.
        """
        card = await self.get_card(card_id)
        if not card:
            msg = f"Subscription card not found: {card_id}"
            raise ValueError(msg)

        updated = card.with_updated_status(SubscriptionStatus.BLOCKED)
        self._cards[card_id] = updated

        logger.info(
            "Subscription blocked",
            card_id=str(card_id),
            sender=card.sender_email,
        )

        return updated

    async def update_frequency(
        self,
        card_id: UUID,
        frequency: SubscriptionFrequency,
    ) -> SubscriptionCard:
        """Update the detected frequency of a subscription.

        Args:
            card_id: ID of card to update.
            frequency: New frequency classification.

        Returns:
            Updated SubscriptionCard.

        Raises:
            ValueError: If card not found.
        """
        card = await self.get_card(card_id)
        if not card:
            msg = f"Subscription card not found: {card_id}"
            raise ValueError(msg)

        updated = card.model_copy(update={"frequency": frequency})
        self._cards[card_id] = updated

        return updated

    async def get_summary(self) -> SubscriptionSummary:
        """Get summary statistics for all subscriptions.

        Returns:
            SubscriptionSummary with aggregated metrics.
        """
        cards = list(self._cards.values())
        return SubscriptionSummary.from_cards(cards)

    async def get_pending_review(self) -> list[SubscriptionCard]:
        """Get subscriptions pending review.

        Returns:
            List of cards with PENDING_REVIEW status.
        """
        return await self.get_all_cards(status=SubscriptionStatus.PENDING_REVIEW)

    async def get_low_engagement(self, threshold: float = 20.0) -> list[SubscriptionCard]:
        """Get subscriptions with low engagement.

        Args:
            threshold: Engagement score threshold.

        Returns:
            List of cards below engagement threshold.
        """
        cards = await self.get_all_cards()
        return [c for c in cards if c.engagement_score < threshold]
