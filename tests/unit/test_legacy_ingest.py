"""Tests for the legacy mail-remediation ingestion engine.

Builds a fake mail-remediation directory tree with synthetic CSVs and
verifies the contract documented in ``mysa_mail/legacy/ingest.py``:

1. Idempotency — re-running with the same file SHA-256 short-circuits.
2. Dry-run reports row counts without writing.
3. Missing files report ``missing_file`` rather than crashing.
4. Per-row mapping produces correctly-shaped legacy_* rows.
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from mysa_mail.legacy.ingest import (
    LEGACY_TARGETS,
    _sha256,
    _to_bool,
    _to_int,
    ingest_all,
    ingest_target,
)
from mysa_mail.legacy.schemas import (
    LegacyFolderLayout,
    LegacyIngestRun,
    LegacyOutlookRule,
    LegacyPersonalSubscription,
    LegacyRuleProposal,
    LegacySubscriptionAudit,
)
from mysa_mail.storage.database import Base


# ── Fixtures ────────────────────────────────────────────────────────────


@pytest.fixture
async def session(tmp_path: Path):
    """Fresh in-memory(-ish) SQLite session with all tables created."""
    db_path = tmp_path / "test.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    async with sessionmaker() as sess:
        yield sess
    await engine.dispose()


def _write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


@pytest.fixture
def fake_mail_remediation(tmp_path: Path) -> Path:
    """Build a fake mail-remediation tree with all five canonical CSVs."""
    root = tmp_path / "mail-remediation"

    _write_csv(
        root
        / "outlook-remediation"
        / "graph-data-combined"
        / "graph_clean_subscription_audit.csv",
        [
            "rank", "domain", "confidence", "message_count",
            "first_seen", "last_seen",
            "probable_sender_emails", "probable_sender_names",
            "list_ids", "unsubscribe_headers",
            "sample_subjects", "sample_message_ids",
        ],
        [
            ["1", "github.com", "high", "11373",
             "2020-01-01", "2026-05-01",
             "notifications@github.com", "GitHub",
             "", "<mailto:unsubscribe@github.com>",
             "PR opened", "<m1@github.com>"],
            ["2", "linkedin.com", "high", "1941",
             "2020-02-01", "2026-04-15",
             "newsletters-noreply@linkedin.com", "LinkedIn",
             "", "",
             "What's next", "<m2@linkedin.com>"],
        ],
    )

    _write_csv(
        root / "outlook-remediation" / "graph-data-combined" / "sender_rule_proposal.csv",
        [
            "recommendation", "sender", "domain", "message_count",
            "target_folder_path", "rule_name", "top_source_folders",
            "sample_subjects", "reason",
        ],
        [
            ["CREATE_RULE", "noreply@github.com", "github.com", "500",
             "Inbox/GitHub", "Auto-file vendor: GitHub",
             "Inbox", "PR notification", "high-volume vendor"],
        ],
    )

    _write_csv(
        root
        / "outlook-remediation"
        / "graph-data-combined"
        / "current_inbox_rules_after_key_people_rules.csv",
        [
            "displayName", "sequence", "isEnabled", "hasError",
            "conditions", "actions", "exceptions", "id",
        ],
        [
            ["Auto-file vendor: GitHub", "10", "true", "false",
             '{"senderContains": ["github.com"]}',
             '{"moveToFolder": "Inbox/GitHub"}',
             "", "AAMkADc1ZjA="],
        ],
    )

    _write_csv(
        root / "outlook-remediation" / "graph-data-combined" / "current_folder_layout_final.csv",
        [
            "path", "displayName", "id", "parentFolderId",
            "childFolderCount", "totalItemCount", "unreadItemCount",
            "wellKnownName",
        ],
        [
            ["Inbox", "Inbox", "AAA=", "", "5", "2804", "972", "inbox"],
            ["Inbox/GitHub", "GitHub", "BBB=", "AAA=", "0", "500", "0", ""],
        ],
    )

    _write_csv(
        root / "email-cleanup" / "output" / "subscriptions_master.csv",
        [
            "suggested_action", "action", "sender_email", "sender_name",
            "root_domain", "count", "recent_count", "category",
            "is_active", "is_dormant", "kill_priority",
            "first_seen", "last_seen", "signals",
            "top_subjects", "in_mailboxes",
            "unsubscribe_url", "unsubscribe_mailto", "notes", "domain",
        ],
        [
            ["UNSUB_NOW", "", "newsletters-noreply@linkedin.com", "LinkedIn",
             "linkedin.com", "1941", "1316", "promo",
             "True", "False", "100",
             "2024-02-08", "2026-05-17", "robot_sender,kw_promo",
             "Why football clubs win", "iCloud:INBOX",
             "https://linkedin.com/unsub", "", "", "linkedin.com"],
        ],
    )

    return root


# ── Helpers ─────────────────────────────────────────────────────────────


class TestHelpers:
    def test_to_int_handles_empty(self):
        assert _to_int("") is None
        assert _to_int(None) is None
        assert _to_int("None") is None
        assert _to_int("abc") is None
        assert _to_int("42") == 42

    def test_to_bool_handles_variants(self):
        assert _to_bool("true") is True
        assert _to_bool("True") is True
        assert _to_bool("1") is True
        assert _to_bool("false") is False
        assert _to_bool("0") is False
        assert _to_bool("") is None
        assert _to_bool(None) is None
        assert _to_bool("maybe") is None

    def test_sha256_is_stable(self, tmp_path: Path):
        path = tmp_path / "x.csv"
        path.write_text("hello", encoding="utf-8")
        h1 = _sha256(path)
        h2 = _sha256(path)
        assert h1 == h2
        assert len(h1) == 64


# ── End-to-end ingest ───────────────────────────────────────────────────


class TestIngestAll:
    async def test_full_ingest_writes_all_five_targets(
        self,
        session: AsyncSession,
        fake_mail_remediation: Path,
    ):
        results = await ingest_all(
            source_root=fake_mail_remediation,
            session=session,
            commit=False,
        )

        # All 5 targets succeeded
        assert len(results) == 5
        statuses = {r.target_name: r.status for r in results}
        assert all(s == "inserted" for s in statuses.values()), statuses

        # Spot-check each table
        sub_audit = (
            await session.execute(select(LegacySubscriptionAudit))
        ).scalars().all()
        assert len(sub_audit) == 2
        domains = {r.domain for r in sub_audit}
        assert domains == {"github.com", "linkedin.com"}

        rules = (await session.execute(select(LegacyOutlookRule))).scalars().all()
        assert len(rules) == 1
        assert rules[0].is_enabled is True
        assert rules[0].has_error is False

        folders = (await session.execute(select(LegacyFolderLayout))).scalars().all()
        assert len(folders) == 2
        assert {f.path for f in folders} == {"Inbox", "Inbox/GitHub"}

        proposals = (await session.execute(select(LegacyRuleProposal))).scalars().all()
        assert len(proposals) == 1

        personal = (
            await session.execute(select(LegacyPersonalSubscription))
        ).scalars().all()
        assert len(personal) == 1
        assert personal[0].suggested_action == "UNSUB_NOW"
        assert personal[0].count == 1941

        # All rows reference an ingest run
        runs = (await session.execute(select(LegacyIngestRun))).scalars().all()
        assert len(runs) == 5
        assert all(r.rows_inserted > 0 for r in runs)

    async def test_second_run_is_idempotent(
        self,
        session: AsyncSession,
        fake_mail_remediation: Path,
    ):
        # First run
        first = await ingest_all(
            source_root=fake_mail_remediation,
            session=session,
            commit=False,
        )
        assert all(r.status == "inserted" for r in first)

        # Second run with same files → all skipped
        second = await ingest_all(
            source_root=fake_mail_remediation,
            session=session,
            commit=False,
        )
        assert all(r.status == "skipped_already_ingested" for r in second), [
            (r.target_name, r.status) for r in second
        ]

        # Row counts unchanged
        runs = (await session.execute(select(LegacyIngestRun))).scalars().all()
        assert len(runs) == 5  # not 10

    async def test_dry_run_writes_nothing(
        self,
        session: AsyncSession,
        fake_mail_remediation: Path,
    ):
        results = await ingest_all(
            source_root=fake_mail_remediation,
            session=session,
            dry_run=True,
            commit=False,
        )
        assert all(r.status == "dry_run" for r in results)
        # Counts are still reported
        assert sum(r.rows_inserted for r in results) > 0

        # But nothing is in the DB
        runs = (await session.execute(select(LegacyIngestRun))).scalars().all()
        assert len(runs) == 0
        sub_audit = (
            await session.execute(select(LegacySubscriptionAudit))
        ).scalars().all()
        assert len(sub_audit) == 0

    async def test_missing_file_reports_status_without_crashing(
        self,
        session: AsyncSession,
        tmp_path: Path,
    ):
        # Source root exists but has no files
        empty_root = tmp_path / "empty-mail-remediation"
        empty_root.mkdir()

        results = await ingest_all(
            source_root=empty_root,
            session=session,
            commit=False,
        )
        assert len(results) == 5
        assert all(r.status == "missing_file" for r in results)

    async def test_target_modification_reingests(
        self,
        session: AsyncSession,
        fake_mail_remediation: Path,
    ):
        """If a source file changes, its SHA differs → new ingest run."""
        # Initial ingest
        await ingest_all(
            source_root=fake_mail_remediation,
            session=session,
            commit=False,
        )

        # Modify one of the source files
        folder_csv = (
            fake_mail_remediation
            / "outlook-remediation"
            / "graph-data-combined"
            / "current_folder_layout_final.csv"
        )
        with folder_csv.open("a", encoding="utf-8") as fh:
            fh.write(
                'Inbox/NewFolder,NewFolder,CCC=,AAA=,0,10,0,\n'
            )

        # Re-ingest just that target
        target = next(
            t for t in LEGACY_TARGETS if t.name == "legacy_folder_layout"
        )
        result = await ingest_target(
            target,
            source_root=fake_mail_remediation,
            session=session,
        )
        assert result.status == "inserted"
        assert result.rows_inserted == 3  # was 2, now 3

        # Two runs for this target now exist (one per SHA)
        folder_runs = (
            await session.execute(
                select(LegacyIngestRun).where(
                    LegacyIngestRun.target_table == "legacy_folder_layout"
                )
            )
        ).scalars().all()
        assert len(folder_runs) == 2
