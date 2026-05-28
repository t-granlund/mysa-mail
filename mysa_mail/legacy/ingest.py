"""Legacy mail-remediation CSV → SQLite ingestion engine.

Reads first-class CSV files from ``~/mail-remediation/`` and lands them as
``legacy_*`` rows. Idempotent via per-file SHA-256 stored in
``legacy_ingest_runs``.

Design:

- One ``IngestTarget`` per file/table pair. Each target declares its
  source path (relative to the mail-remediation root), target table, and
  a row-mapper function that turns a CSV ``dict`` row into an ORM instance.
- A single ``ingest_target`` runner does the SHA-256 check + idempotency
  short-circuit + streaming insert + ingest-run row.
- ``ingest_all`` iterates ``LEGACY_TARGETS``, returns an aggregate result.

YAGNI choices:

- No pandas. `csv.DictReader` is enough for files in the ~MB range we
  actually ingest (raw 13 MB blobs are intentionally excluded — see
  INGESTION_TARGETS.md "Throw-away" section).
- No streaming chunked commits. Largest file is ``subscriptions_master.csv``
  at ~5k rows. A single ``session.add_all`` + commit handles it fine.
- No schema migrations across runs. If a target's columns change, you
  bump the file name (or re-baseline by truncating the table).
"""

from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from mysa_mail.legacy.schemas import (
    Base,
    LegacyFolderLayout,
    LegacyIngestRun,
    LegacyOutlookRule,
    LegacyPersonalSubscription,
    LegacyRuleProposal,
    LegacySubscriptionAudit,
)
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


# ── Helpers ─────────────────────────────────────────────────────────────


def _sha256(path: Path) -> str:
    """SHA-256 of file contents. Streamed so multi-MB files don't blow heap."""
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _to_int(value: str | None) -> int | None:
    """CSV-safe integer parse. Empty string / 'None' / unparseable → None."""
    if value is None or value == "" or value.lower() == "none":
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _to_bool(value: str | None) -> bool | None:
    """CSV-safe bool parse. Accepts True/False/true/1/0/etc."""
    if value is None or value == "":
        return None
    v = value.strip().lower()
    if v in {"true", "1", "yes", "y"}:
        return True
    if v in {"false", "0", "no", "n"}:
        return False
    return None


# ── Row mappers ─────────────────────────────────────────────────────────


def _map_subscription_audit(row: dict[str, str], run_id: str) -> Base:
    return LegacySubscriptionAudit(
        run_id=run_id,
        rank=_to_int(row.get("rank")),
        domain=row.get("domain", "").strip(),
        confidence=row.get("confidence") or None,
        message_count=_to_int(row.get("message_count")),
        first_seen=row.get("first_seen") or None,
        last_seen=row.get("last_seen") or None,
        probable_sender_emails=row.get("probable_sender_emails") or None,
        probable_sender_names=row.get("probable_sender_names") or None,
        list_ids=row.get("list_ids") or None,
        unsubscribe_headers=row.get("unsubscribe_headers") or None,
        sample_subjects=row.get("sample_subjects") or None,
        sample_message_ids=row.get("sample_message_ids") or None,
    )


def _map_rule_proposal(row: dict[str, str], run_id: str) -> Base:
    return LegacyRuleProposal(
        run_id=run_id,
        recommendation=row.get("recommendation") or None,
        sender=row.get("sender") or None,
        domain=row.get("domain") or None,
        message_count=_to_int(row.get("message_count")),
        target_folder_path=row.get("target_folder_path") or None,
        rule_name=row.get("rule_name") or None,
        top_source_folders=row.get("top_source_folders") or None,
        sample_subjects=row.get("sample_subjects") or None,
        reason=row.get("reason") or None,
    )


def _map_outlook_rule(row: dict[str, str], run_id: str) -> Base:
    return LegacyOutlookRule(
        run_id=run_id,
        display_name=row.get("displayName") or None,
        sequence=_to_int(row.get("sequence")),
        is_enabled=_to_bool(row.get("isEnabled")),
        has_error=_to_bool(row.get("hasError")),
        conditions=row.get("conditions") or None,
        actions=row.get("actions") or None,
        exceptions=row.get("exceptions") or None,
        outlook_rule_id=row.get("id") or None,
    )


def _map_folder_layout(row: dict[str, str], run_id: str) -> Base:
    return LegacyFolderLayout(
        run_id=run_id,
        path=row.get("path", "").strip(),
        display_name=row.get("displayName") or None,
        outlook_folder_id=row.get("id") or None,
        parent_folder_id=row.get("parentFolderId") or None,
        child_folder_count=_to_int(row.get("childFolderCount")),
        total_item_count=_to_int(row.get("totalItemCount")),
        unread_item_count=_to_int(row.get("unreadItemCount")),
        well_known_name=row.get("wellKnownName") or None,
    )


def _map_personal_subscription(row: dict[str, str], run_id: str) -> Base:
    return LegacyPersonalSubscription(
        run_id=run_id,
        suggested_action=row.get("suggested_action") or None,
        action=row.get("action") or None,
        sender_email=row.get("sender_email") or None,
        sender_name=row.get("sender_name") or None,
        root_domain=row.get("root_domain") or None,
        count=_to_int(row.get("count")),
        recent_count=_to_int(row.get("recent_count")),
        category=row.get("category") or None,
        is_active=_to_bool(row.get("is_active")),
        is_dormant=_to_bool(row.get("is_dormant")),
        kill_priority=_to_int(row.get("kill_priority")),
        first_seen=row.get("first_seen") or None,
        last_seen=row.get("last_seen") or None,
        signals=row.get("signals") or None,
        top_subjects=row.get("top_subjects") or None,
        in_mailboxes=row.get("in_mailboxes") or None,
        unsubscribe_url=row.get("unsubscribe_url") or None,
        unsubscribe_mailto=row.get("unsubscribe_mailto") or None,
        notes=row.get("notes") or None,
        domain=row.get("domain") or None,
    )


# ── Target registry ─────────────────────────────────────────────────────


@dataclass(frozen=True)
class IngestTarget:
    """A single source-file → table mapping."""

    name: str
    """Human-readable identifier (also the target table name)."""
    relative_path: str
    """Path under the mail-remediation source root."""
    row_mapper: Callable[[dict[str, str], str], Base]
    """``(csv_row, run_id) -> ORM instance``."""
    required_in_impl_5: bool
    """Whether this target is canonical per IMPL §5 vs. a proposed addition."""


LEGACY_TARGETS: tuple[IngestTarget, ...] = (
    IngestTarget(
        name="legacy_subscription_audit",
        relative_path=(
            "outlook-remediation/graph-data-combined/"
            "graph_clean_subscription_audit.csv"
        ),
        row_mapper=_map_subscription_audit,
        required_in_impl_5=True,
    ),
    IngestTarget(
        name="legacy_rule_proposals",
        relative_path="outlook-remediation/graph-data-combined/sender_rule_proposal.csv",
        row_mapper=_map_rule_proposal,
        required_in_impl_5=True,
    ),
    IngestTarget(
        name="legacy_outlook_rules",
        relative_path=(
            "outlook-remediation/graph-data-combined/"
            "current_inbox_rules_after_key_people_rules.csv"
        ),
        row_mapper=_map_outlook_rule,
        required_in_impl_5=True,
    ),
    IngestTarget(
        name="legacy_folder_layout",
        relative_path=(
            "outlook-remediation/graph-data-combined/current_folder_layout_final.csv"
        ),
        row_mapper=_map_folder_layout,
        required_in_impl_5=True,
    ),
    IngestTarget(
        name="legacy_personal_subscriptions",
        relative_path="email-cleanup/output/subscriptions_master.csv",
        row_mapper=_map_personal_subscription,
        required_in_impl_5=False,  # proposed addition per INGESTION_TARGETS.md
    ),
)


# ── Result shapes ───────────────────────────────────────────────────────


@dataclass(frozen=True)
class IngestResult:
    """Outcome of ingesting a single ``IngestTarget``."""

    target_name: str
    source_path: Path
    status: str
    """One of: ``inserted``, ``skipped_already_ingested``, ``missing_file``, ``dry_run``."""
    rows_inserted: int = 0
    file_sha256: str | None = None
    run_id: str | None = None
    notes: str | None = None


# ── Runner ──────────────────────────────────────────────────────────────


async def ingest_target(
    target: IngestTarget,
    *,
    source_root: Path,
    session: AsyncSession,
    dry_run: bool = False,
) -> IngestResult:
    """Ingest a single target. Idempotent.

    Returns a :class:`IngestResult` describing what happened. Errors during
    row parsing raise — callers should wrap if they want partial-success
    semantics across targets.
    """
    source_path = (source_root / target.relative_path).resolve()

    if not source_path.is_file():
        logger.warning(
            "Legacy ingest target missing",
            target=target.name,
            path=str(source_path),
        )
        return IngestResult(
            target_name=target.name,
            source_path=source_path,
            status="missing_file",
            notes=f"File not found at {source_path}",
        )

    file_hash = _sha256(source_path)

    # Idempotency check
    existing = await session.execute(
        select(LegacyIngestRun).where(
            LegacyIngestRun.target_table == target.name,
            LegacyIngestRun.file_sha256 == file_hash,
        )
    )
    prior_run = existing.scalar_one_or_none()
    if prior_run is not None:
        return IngestResult(
            target_name=target.name,
            source_path=source_path,
            status="skipped_already_ingested",
            rows_inserted=prior_run.rows_inserted,
            file_sha256=file_hash,
            run_id=prior_run.id,
            notes=f"SHA-256 already in legacy_ingest_runs (run_id={prior_run.id})",
        )

    if dry_run:
        # Count rows without writing
        with source_path.open("r", encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            row_count = sum(1 for _ in reader)
        return IngestResult(
            target_name=target.name,
            source_path=source_path,
            status="dry_run",
            rows_inserted=row_count,
            file_sha256=file_hash,
            notes=f"DRY RUN — would insert {row_count} rows",
        )

    # Real ingest. Create the run row first so legacy_* FKs are valid.
    run = LegacyIngestRun(
        source_path=str(source_path),
        file_sha256=file_hash,
        target_table=target.name,
        rows_inserted=0,
    )
    session.add(run)
    await session.flush()  # populate run.id

    instances: list[Base] = []
    with source_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for csv_row in reader:
            instances.append(target.row_mapper(csv_row, run.id))

    session.add_all(instances)
    run.rows_inserted = len(instances)
    await session.flush()

    logger.info(
        "Legacy ingest complete",
        target=target.name,
        rows=len(instances),
        sha256=file_hash[:12],
    )

    return IngestResult(
        target_name=target.name,
        source_path=source_path,
        status="inserted",
        rows_inserted=len(instances),
        file_sha256=file_hash,
        run_id=run.id,
    )


async def ingest_all(
    *,
    source_root: Path,
    session: AsyncSession,
    targets: Sequence[IngestTarget] = LEGACY_TARGETS,
    dry_run: bool = False,
    commit: bool = True,
) -> list[IngestResult]:
    """Run every target in order. ``commit=False`` lets tests use rollback."""
    results: list[IngestResult] = []
    for target in targets:
        result = await ingest_target(
            target,
            source_root=source_root,
            session=session,
            dry_run=dry_run,
        )
        results.append(result)
    if commit and not dry_run:
        await session.commit()
    return results
