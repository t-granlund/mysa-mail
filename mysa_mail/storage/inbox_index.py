"""Inbox Index - Persistent Analytics for Email Patterns.

This module provides analytics tracking for email patterns including:
- Sender/domain volume and trends
- Reply rates per sender
- Mailing list signals (List-Unsubscribe, list-id)
- Thread state tracking (owed replies vs waiting on responses)

Example:
    >>> from mysa_mail.storage.inbox_index import InboxIndexService
    >>> service = InboxIndexService()
    >>> await service.index_message(message)
    >>> stats = await service.get_sender_stats("newsletter@example.com")
    >>> print(f"Volume: {stats.message_count_30d}/month")
"""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from mysa_mail.models.email import EmailMessage
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class ThreadState(StrEnum):
    """Thread/conversation state for reply tracking."""

    OPEN_LOOP = "open_loop"  # Conversation active, no action needed
    I_OWE_REPLY = "i_owe_reply"  # I need to respond
    WAITING_ON_RESPONSE = "waiting_on_response"  # They need to respond
    RESOLVED = "resolved"  # Conversation complete
    UNKNOWN = "unknown"  # Can't determine state


class SenderType(StrEnum):
    """Classification of sender types."""

    HUMAN = "human"  # Real person
    MAILING_LIST = "mailing_list"  # Newsletter/subscription
    AUTOMATION = "automation"  # Automated notifications
    TRANSACTIONAL = "transactional"  # Receipts, confirmations
    UNKNOWN = "unknown"


@dataclass
class SenderStats:
    """Statistics for a single sender.

    Attributes:
        sender_email: Email address of the sender.
        sender_domain: Domain of the sender.
        display_name: Display name if known.
        sender_type: Classification of sender type.
        first_seen: When first message was received.
        last_seen: When most recent message was received.
        message_count_30d: Messages in last 30 days.
        message_count_90d: Messages in last 90 days.
        message_count_total: Total messages ever.
        reply_count: Number of times user replied.
        reply_rate: Percentage of messages replied to.
        avg_response_time_hours: Average time to respond.
        has_list_unsubscribe: Has List-Unsubscribe header.
        has_list_id: Has list-id header.
        list_id: The list-id value if present.
        unsubscribe_url: Unsubscribe URL if present.
        is_mailing_list: Detected as mailing list.
        sample_subjects: Recent subject lines.
        thread_states: Count of threads by state.
    """

    sender_email: str
    sender_domain: str
    display_name: str | None = None
    sender_type: SenderType = SenderType.UNKNOWN
    first_seen: datetime = field(default_factory=lambda: datetime.now(UTC))
    last_seen: datetime = field(default_factory=lambda: datetime.now(UTC))
    message_count_30d: int = 0
    message_count_90d: int = 0
    message_count_total: int = 0
    reply_count: int = 0
    reply_rate: float = 0.0
    avg_response_time_hours: float | None = None
    has_list_unsubscribe: bool = False
    has_list_id: bool = False
    list_id: str | None = None
    unsubscribe_url: str | None = None
    unsubscribe_mailto: str | None = None
    is_mailing_list: bool = False
    sample_subjects: list[str] = field(default_factory=list)
    thread_states: dict[str, int] = field(default_factory=dict)


@dataclass
class DomainStats:
    """Aggregate statistics for a domain.

    Attributes:
        domain: The domain.
        sender_count: Number of unique senders.
        message_count_30d: Messages in last 30 days.
        message_count_90d: Messages in last 90 days.
        is_known_business: Matches known business domains.
        business_bucket: If known, which business bucket.
        top_senders: Top senders by volume.
        mailing_list_count: Number of mailing list senders.
    """

    domain: str
    sender_count: int = 0
    message_count_30d: int = 0
    message_count_90d: int = 0
    is_known_business: bool = False
    business_bucket: str | None = None
    top_senders: list[str] = field(default_factory=list)
    mailing_list_count: int = 0


@dataclass
class ThreadInfo:
    """Information about an email thread.

    Attributes:
        conversation_id: Graph conversation ID.
        subject: Thread subject.
        participants: Email addresses in thread.
        message_count: Total messages in thread.
        last_message_at: When last message was sent.
        last_sender: Who sent the last message.
        state: Current thread state.
        i_participated: Whether user is in the thread.
        my_last_message_at: When user last replied.
        awaiting_my_reply: Whether user needs to respond.
    """

    conversation_id: str
    subject: str
    participants: list[str] = field(default_factory=list)
    message_count: int = 0
    last_message_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    last_sender: str | None = None
    state: ThreadState = ThreadState.UNKNOWN
    i_participated: bool = False
    my_last_message_at: datetime | None = None
    awaiting_my_reply: bool = False


class VolumeTrend(BaseModel):
    """Volume trend for a sender/domain over time."""

    period_days: int = 30
    current_volume: int = 0
    previous_volume: int = 0
    change_percent: float = 0.0
    trend: str = "stable"  # increasing, decreasing, stable


class InboxAnalytics(BaseModel):
    """Aggregate inbox analytics.

    Attributes:
        as_of: When analytics were computed.
        total_messages_30d: Total messages in 30 days.
        total_messages_90d: Total messages in 90 days.
        unique_senders_30d: Unique senders in 30 days.
        unique_domains_30d: Unique domains in 30 days.
        mailing_list_count: Number of mailing lists detected.
        automation_count: Number of automation senders.
        human_sender_count: Number of human senders.
        owed_replies_count: Threads awaiting user reply.
        waiting_on_count: Threads waiting on others.
        top_senders_by_volume: Top 20 senders by volume.
        top_domains_by_volume: Top 20 domains by volume.
        recommended_unsubscribes: Low-engagement mailing lists.
    """

    as_of: datetime = Field(default_factory=lambda: datetime.now(UTC))
    total_messages_30d: int = 0
    total_messages_90d: int = 0
    unique_senders_30d: int = 0
    unique_domains_30d: int = 0
    mailing_list_count: int = 0
    automation_count: int = 0
    human_sender_count: int = 0
    owed_replies_count: int = 0
    waiting_on_count: int = 0
    top_senders_by_volume: list[dict[str, Any]] = Field(default_factory=list)
    top_domains_by_volume: list[dict[str, Any]] = Field(default_factory=list)
    recommended_unsubscribes: list[dict[str, Any]] = Field(default_factory=list)


class InboxIndexService:
    """Service for indexing and analyzing inbox patterns.

    Provides persistent analytics tracking for email patterns,
    sender behavior, and thread states.
    """

    def __init__(self, user_email: str | None = None) -> None:
        """Initialize inbox index service.

        Args:
            user_email: The user's email address for reply tracking.
        """
        self.user_email = user_email
        self._sender_stats: dict[str, SenderStats] = {}
        self._domain_stats: dict[str, DomainStats] = {}
        self._threads: dict[str, ThreadInfo] = {}
        self._message_timestamps: dict[str, list[datetime]] = defaultdict(list)

    async def index_message(self, message: EmailMessage) -> SenderStats:
        """Index a message and update sender statistics.

        Args:
            message: Email message to index.

        Returns:
            Updated SenderStats for the sender.
        """
        if not message.from_address:
            raise ValueError("Message has no sender")

        sender_email = message.from_address.email.lower()
        sender_domain = message.from_address.domain

        # Get or create sender stats
        if sender_email not in self._sender_stats:
            self._sender_stats[sender_email] = SenderStats(
                sender_email=sender_email,
                sender_domain=sender_domain,
                display_name=message.from_address.name,
                first_seen=message.received_at,
            )

        stats = self._sender_stats[sender_email]

        # Update basic stats
        stats.last_seen = max(stats.last_seen, message.received_at)
        stats.message_count_total += 1
        self._message_timestamps[sender_email].append(message.received_at)

        # Update time-windowed counts
        now = datetime.now(UTC)
        stats.message_count_30d = sum(
            1 for ts in self._message_timestamps[sender_email] if (now - ts).days <= 30
        )
        stats.message_count_90d = sum(
            1 for ts in self._message_timestamps[sender_email] if (now - ts).days <= 90
        )

        # Extract mailing list signals
        if message.list_unsubscribe:
            stats.has_list_unsubscribe = True
            # Parse unsubscribe header
            if message.list_unsubscribe.startswith("http"):
                stats.unsubscribe_url = message.list_unsubscribe
            elif message.list_unsubscribe.startswith("mailto:"):
                stats.unsubscribe_mailto = message.list_unsubscribe
            elif "<" in message.list_unsubscribe:
                # Parse <mailto:...>, <http://...>
                import re

                urls = re.findall(r"<([^>]+)>", message.list_unsubscribe)
                for url in urls:
                    if url.startswith("http"):
                        stats.unsubscribe_url = url
                    elif url.startswith("mailto:"):
                        stats.unsubscribe_mailto = url

        if message.list_id:
            stats.has_list_id = True
            stats.list_id = message.list_id

        # Determine if mailing list
        stats.is_mailing_list = (
            stats.has_list_unsubscribe
            or stats.has_list_id
            or self._detect_mailing_list_patterns(message)
        )

        # Update sender type
        if stats.is_mailing_list:
            stats.sender_type = SenderType.MAILING_LIST
        elif self._detect_automation_patterns(message):
            stats.sender_type = SenderType.AUTOMATION
        elif self._detect_transactional_patterns(message):
            stats.sender_type = SenderType.TRANSACTIONAL
        else:
            stats.sender_type = SenderType.HUMAN

        # Update sample subjects
        if message.subject and message.subject not in stats.sample_subjects:
            stats.sample_subjects.append(message.subject)
            if len(stats.sample_subjects) > 10:
                stats.sample_subjects = stats.sample_subjects[-10:]

        # Update thread info
        if message.conversation_id:
            await self._update_thread_info(message)

        # Update domain stats
        await self._update_domain_stats(sender_domain, sender_email)

        logger.debug(
            "Indexed message",
            sender=sender_email,
            type=stats.sender_type.value,
            is_mailing_list=stats.is_mailing_list,
        )

        return stats

    async def _update_thread_info(self, message: EmailMessage) -> None:
        """Update thread information from a message."""
        conv_id = message.conversation_id
        if not conv_id:
            return

        if conv_id not in self._threads:
            self._threads[conv_id] = ThreadInfo(
                conversation_id=conv_id,
                subject=message.subject or "",
            )

        thread = self._threads[conv_id]
        thread.message_count += 1
        thread.last_message_at = max(thread.last_message_at, message.received_at)

        if message.from_address:
            sender = message.from_address.email.lower()
            thread.last_sender = sender
            if sender not in thread.participants:
                thread.participants.append(sender)

            # Check if this is the user's message
            if self.user_email and sender == self.user_email.lower():
                thread.i_participated = True
                thread.my_last_message_at = message.received_at

        # Determine thread state
        thread.state = self._determine_thread_state(thread)
        thread.awaiting_my_reply = thread.state == ThreadState.I_OWE_REPLY

    def _determine_thread_state(self, thread: ThreadInfo) -> ThreadState:
        """Determine the current state of a thread."""
        if not self.user_email:
            return ThreadState.UNKNOWN

        user_lower = self.user_email.lower()

        # If last sender is user, waiting on response
        if thread.last_sender == user_lower:
            return ThreadState.WAITING_ON_RESPONSE

        # If last sender is someone else and user participated
        if thread.i_participated and thread.last_sender != user_lower:
            return ThreadState.I_OWE_REPLY

        # If user never participated, it's an open loop
        if not thread.i_participated:
            return ThreadState.OPEN_LOOP

        return ThreadState.UNKNOWN

    async def _update_domain_stats(self, domain: str, sender_email: str) -> None:
        """Update domain-level statistics."""
        if domain not in self._domain_stats:
            self._domain_stats[domain] = DomainStats(domain=domain)

        stats = self._domain_stats[domain]

        # Count unique senders
        senders_for_domain = [s for s in self._sender_stats.values() if s.sender_domain == domain]
        stats.sender_count = len(senders_for_domain)

        # Aggregate message counts
        stats.message_count_30d = sum(s.message_count_30d for s in senders_for_domain)
        stats.message_count_90d = sum(s.message_count_90d for s in senders_for_domain)

        # Count mailing lists
        stats.mailing_list_count = sum(1 for s in senders_for_domain if s.is_mailing_list)

        # Top senders
        top = sorted(senders_for_domain, key=lambda s: s.message_count_30d, reverse=True)
        stats.top_senders = [s.sender_email for s in top[:5]]

        # Check known business domains
        stats.is_known_business, stats.business_bucket = self._check_business_domain(domain)

    def _check_business_domain(self, domain: str) -> tuple[bool, str | None]:
        """Check if domain is a known business domain."""
        from mysa_mail.models.bucket import StorageBucket

        business_domains = {
            "primary.example.com": StorageBucket.WORK_PRIMARY,
            "branda.example.com": StorageBucket.WORK_BRAND_A,
            "branda-bar.example.com": StorageBucket.WORK_BRAND_A,
            "branda-modern.example.com": StorageBucket.WORK_BRAND_A,
            "brandb.example.com": StorageBucket.WORK_BRAND_B,
            "brandc-cuts.example.com": StorageBucket.WORK_BRAND_C,
        }

        domain_lower = domain.lower()
        for pattern, bucket in business_domains.items():
            if pattern in domain_lower:
                return True, bucket.value

        return False, None

    def _detect_mailing_list_patterns(self, message: EmailMessage) -> bool:
        """Detect mailing list patterns from email content."""
        indicators = 0

        # Check sender patterns
        if message.from_address:
            sender = message.from_address.email.lower()
            if any(x in sender for x in ["newsletter", "digest", "updates", "noreply", "news@"]):
                indicators += 1

        # Check subject patterns
        if message.subject:
            subject_lower = message.subject.lower()
            if any(
                x in subject_lower for x in ["weekly", "daily", "digest", "newsletter", "roundup"]
            ):
                indicators += 1

        # Check body for unsubscribe
        if message.body_preview:
            preview_lower = message.body_preview.lower()
            if "unsubscribe" in preview_lower:
                indicators += 1

        return indicators >= 2

    def _detect_automation_patterns(self, message: EmailMessage) -> bool:
        """Detect automated notification patterns."""
        if message.from_address:
            sender = message.from_address.email.lower()
            if any(
                x in sender
                for x in ["noreply", "no-reply", "donotreply", "notifications", "alerts", "system"]
            ):
                return True

        if message.x_mailer:
            if any(
                x in message.x_mailer.lower()
                for x in ["automated", "system", "mailchimp", "sendgrid"]
            ):
                return True

        return False

    def _detect_transactional_patterns(self, message: EmailMessage) -> bool:
        """Detect transactional email patterns."""
        if message.subject:
            subject_lower = message.subject.lower()
            return any(
                x in subject_lower
                for x in [
                    "receipt",
                    "invoice",
                    "order confirmation",
                    "shipping",
                    "payment",
                    "transaction",
                    "purchase",
                    "your order",
                ]
            )
        return False

    async def get_sender_stats(self, sender_email: str) -> SenderStats | None:
        """Get statistics for a specific sender."""
        return self._sender_stats.get(sender_email.lower())

    async def get_domain_stats(self, domain: str) -> DomainStats | None:
        """Get statistics for a specific domain."""
        return self._domain_stats.get(domain.lower())

    async def get_thread_info(self, conversation_id: str) -> ThreadInfo | None:
        """Get information about a thread."""
        return self._threads.get(conversation_id)

    async def get_owed_replies(self) -> list[ThreadInfo]:
        """Get all threads where user owes a reply."""
        return [t for t in self._threads.values() if t.state == ThreadState.I_OWE_REPLY]

    async def get_waiting_on(self) -> list[ThreadInfo]:
        """Get all threads waiting on a response from others."""
        return [t for t in self._threads.values() if t.state == ThreadState.WAITING_ON_RESPONSE]

    async def get_mailing_lists(self) -> list[SenderStats]:
        """Get all detected mailing lists."""
        return [s for s in self._sender_stats.values() if s.is_mailing_list]

    async def get_top_senders(
        self,
        limit: int = 20,
        days: int = 30,
    ) -> list[SenderStats]:
        """Get top senders by volume."""
        senders = list(self._sender_stats.values())
        if days == 30:
            senders.sort(key=lambda s: s.message_count_30d, reverse=True)
        else:
            senders.sort(key=lambda s: s.message_count_90d, reverse=True)
        return senders[:limit]

    async def get_top_domains(
        self,
        limit: int = 20,
        days: int = 30,
    ) -> list[DomainStats]:
        """Get top domains by volume."""
        domains = list(self._domain_stats.values())
        if days == 30:
            domains.sort(key=lambda d: d.message_count_30d, reverse=True)
        else:
            domains.sort(key=lambda d: d.message_count_90d, reverse=True)
        return domains[:limit]

    async def get_recommended_unsubscribes(
        self,
        max_engagement_rate: float = 0.1,
        min_messages: int = 5,
    ) -> list[SenderStats]:
        """Get mailing lists recommended for unsubscription.

        Returns mailing lists with low engagement (low reply rate)
        and high volume.
        """
        candidates = [
            s
            for s in self._sender_stats.values()
            if s.is_mailing_list
            and s.message_count_30d >= min_messages
            and s.reply_rate <= max_engagement_rate
            and s.has_list_unsubscribe
        ]

        # Sort by volume (highest first - most benefit from unsubscribing)
        candidates.sort(key=lambda s: s.message_count_30d, reverse=True)
        return candidates

    async def compute_analytics(self) -> InboxAnalytics:
        """Compute comprehensive inbox analytics."""
        now = datetime.now(UTC)

        # Aggregate stats
        senders_30d = [s for s in self._sender_stats.values() if s.message_count_30d > 0]
        domains_30d = [d for d in self._domain_stats.values() if d.message_count_30d > 0]

        analytics = InboxAnalytics(
            as_of=now,
            total_messages_30d=sum(s.message_count_30d for s in self._sender_stats.values()),
            total_messages_90d=sum(s.message_count_90d for s in self._sender_stats.values()),
            unique_senders_30d=len(senders_30d),
            unique_domains_30d=len(domains_30d),
            mailing_list_count=sum(1 for s in self._sender_stats.values() if s.is_mailing_list),
            automation_count=sum(
                1 for s in self._sender_stats.values() if s.sender_type == SenderType.AUTOMATION
            ),
            human_sender_count=sum(
                1 for s in self._sender_stats.values() if s.sender_type == SenderType.HUMAN
            ),
            owed_replies_count=sum(
                1 for t in self._threads.values() if t.state == ThreadState.I_OWE_REPLY
            ),
            waiting_on_count=sum(
                1 for t in self._threads.values() if t.state == ThreadState.WAITING_ON_RESPONSE
            ),
        )

        # Top senders
        top_senders = await self.get_top_senders(limit=20)
        analytics.top_senders_by_volume = [
            {
                "email": s.sender_email,
                "count": s.message_count_30d,
                "type": s.sender_type.value,
            }
            for s in top_senders
        ]

        # Top domains
        top_domains = await self.get_top_domains(limit=20)
        analytics.top_domains_by_volume = [
            {
                "domain": d.domain,
                "count": d.message_count_30d,
                "is_business": d.is_known_business,
            }
            for d in top_domains
        ]

        # Recommended unsubscribes
        unsubs = await self.get_recommended_unsubscribes()
        analytics.recommended_unsubscribes = [
            {
                "email": s.sender_email,
                "count": s.message_count_30d,
                "unsubscribe_url": s.unsubscribe_url,
            }
            for s in unsubs[:10]
        ]

        return analytics

    async def record_reply(
        self,
        sender_email: str,
        reply_time: datetime | None = None,
    ) -> None:
        """Record that user replied to a sender."""
        sender_email = sender_email.lower()
        if sender_email in self._sender_stats:
            stats = self._sender_stats[sender_email]
            stats.reply_count += 1
            if stats.message_count_total > 0:
                stats.reply_rate = stats.reply_count / stats.message_count_total

            logger.debug(
                "Recorded reply",
                sender=sender_email,
                reply_rate=stats.reply_rate,
            )
