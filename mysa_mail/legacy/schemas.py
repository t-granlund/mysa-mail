"""SQLAlchemy tables for legacy mail-remediation data.

One table per first-class ingestion target listed in
``~/mail-remediation/INGESTION_TARGETS.md``. Plus ``legacy_ingest_runs`` to
record which files have already been imported (idempotency key).

All legacy_* tables share a ``run_id`` FK to ``legacy_ingest_runs`` so we
can roll back a single ingest run if needed and trace any row back to its
source file + SHA-256.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import JSON, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from mysa_mail.storage.database import Base


# ── Ingestion run metadata ──────────────────────────────────────────────


class LegacyIngestRun(Base):
    """One row per file successfully ingested.

    The presence of ``(source_path, file_sha256, target_table)`` is what
    makes ingestion idempotent: a second ingest with the same SHA short-
    circuits before doing any work.
    """

    __tablename__ = "legacy_ingest_runs"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    source_path: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    """Absolute filesystem path the data came from (for traceability)."""

    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    """SHA-256 of the source file at ingest time."""

    target_table: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    """e.g. ``"legacy_subscription_audit"``."""

    rows_inserted: Mapped[int] = mapped_column(Integer, default=0)
    """Number of rows successfully written. Audit-friendly."""

    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


# ── Outlook-remediation tables ──────────────────────────────────────────


class LegacySubscriptionAudit(Base):
    """Historical subscription-domain audit from ``graph_clean_subscription_audit.csv``.

    Joined to ``subscription_cards`` by sender email at runtime to provide
    the "we already saw this" backstop for SubscriptionManager.
    """

    __tablename__ = "legacy_subscription_audit"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(String(36), index=True)

    rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    domain: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    confidence: Mapped[str | None] = mapped_column(String(32), nullable=True)
    message_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    first_seen: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_seen: Mapped[str | None] = mapped_column(String(64), nullable=True)
    probable_sender_emails: Mapped[str | None] = mapped_column(Text, nullable=True)
    probable_sender_names: Mapped[str | None] = mapped_column(Text, nullable=True)
    list_ids: Mapped[str | None] = mapped_column(Text, nullable=True)
    unsubscribe_headers: Mapped[str | None] = mapped_column(Text, nullable=True)
    sample_subjects: Mapped[str | None] = mapped_column(Text, nullable=True)
    sample_message_ids: Mapped[str | None] = mapped_column(Text, nullable=True)


class LegacyRuleProposal(Base):
    """Pre-baked rule proposals from ``sender_rule_proposal.csv``.

    Imported with ``status='ARCHIVED_PROPOSAL'`` so Mysa Mail's rule engine
    can surface them as suggestions without auto-applying.
    """

    __tablename__ = "legacy_rule_proposals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(String(36), index=True)

    recommendation: Mapped[str | None] = mapped_column(String(64), nullable=True)
    sender: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    domain: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    message_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    target_folder_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    rule_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    top_source_folders: Mapped[str | None] = mapped_column(Text, nullable=True)
    sample_subjects: Mapped[str | None] = mapped_column(Text, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class LegacyOutlookRule(Base):
    """Existing server-side Outlook rules from ``current_inbox_rules_after_*.csv``.

    **Critical:** Mysa Mail's rule engine must NOT create rules that conflict
    with these — same sender + different target folder = ambiguity. The
    rule-conflict detector reads this table.
    """

    __tablename__ = "legacy_outlook_rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(String(36), index=True)

    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    sequence: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_enabled: Mapped[bool | None] = mapped_column(nullable=True)
    has_error: Mapped[bool | None] = mapped_column(nullable=True)
    conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    """JSON string of conditions as exported by Graph."""
    actions: Mapped[str | None] = mapped_column(Text, nullable=True)
    exceptions: Mapped[str | None] = mapped_column(Text, nullable=True)
    outlook_rule_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    """Graph rule ID; lets us reconcile if a rule changes server-side."""


class LegacyFolderLayout(Base):
    """Target Outlook folder taxonomy from ``current_folder_layout_final.csv``.

    Maps to ``requirements.md`` §4 storage buckets. The legacy_* prefix is
    historical — these folder paths are still authoritative on Outlook today.
    """

    __tablename__ = "legacy_folder_layout"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(String(36), index=True)

    path: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    outlook_folder_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    parent_folder_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    child_folder_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_item_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    unread_item_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    well_known_name: Mapped[str | None] = mapped_column(String(64), nullable=True)


# ── email-cleanup tables (proposed addition to IMPL §5) ─────────────────


class LegacyPersonalSubscription(Base):
    """Personal-account subscription decisions from ``subscriptions_master.csv``.

    Spans Apple + Gmail + iCloud. Carries the user's prior UNSUB_NOW / KEEP /
    REVIEW choices so they're not asked again about 1,941 LinkedIn newsletters.

    **NOT yet in IMPL §5** — proposed addition pending Tyler's review.
    Tracked in ``~/mail-remediation/INGESTION_TARGETS.md``.
    """

    __tablename__ = "legacy_personal_subscriptions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(String(36), index=True)

    suggested_action: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    action: Mapped[str | None] = mapped_column(String(64), nullable=True)
    sender_email: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    sender_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    root_domain: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recent_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    is_active: Mapped[bool | None] = mapped_column(nullable=True)
    is_dormant: Mapped[bool | None] = mapped_column(nullable=True)
    kill_priority: Mapped[int | None] = mapped_column(Integer, nullable=True)
    first_seen: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_seen: Mapped[str | None] = mapped_column(String(64), nullable=True)
    signals: Mapped[str | None] = mapped_column(Text, nullable=True)
    top_subjects: Mapped[str | None] = mapped_column(Text, nullable=True)
    in_mailboxes: Mapped[str | None] = mapped_column(Text, nullable=True)
    unsubscribe_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    unsubscribe_mailto: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain: Mapped[str | None] = mapped_column(String(255), nullable=True)
