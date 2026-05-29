"""Tests for the Apple Mail.app Envelope Index reader.

This Mac may or may not have Apple Mail.app data. To make tests deterministic
and cross-machine, we build a synthetic SQLite database that matches the
expected ``Envelope Index`` schema subset used by ``apple_native``.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest

from mysa_mail.providers.apple_native import (
    AppleNativeReader,
    EnvelopeIndexNotFound,
    EnvelopeIndexSchemaMismatch,
    _epoch_to_datetime,
    find_envelope_index_path,
)


# ── Fixtures ────────────────────────────────────────────────────────────


def _build_synthetic_envelope_index(path: Path) -> None:
    """Create a minimal Envelope Index DB at ``path`` with a few messages.

    Schema is a subset of Apple Mail's V10 (Sonoma) layout — only what
    ``apple_native`` actually reads.
    """
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE mailboxes (
            ROWID INTEGER PRIMARY KEY,
            url   TEXT NOT NULL
        );
        CREATE TABLE subjects (
            ROWID   INTEGER PRIMARY KEY,
            subject TEXT
        );
        CREATE TABLE addresses (
            ROWID   INTEGER PRIMARY KEY,
            address TEXT
        );
        CREATE TABLE messages (
            ROWID           INTEGER PRIMARY KEY,
            message_id      TEXT,
            mailbox         INTEGER,
            subject         INTEGER,
            sender          INTEGER,
            date_sent       INTEGER,
            date_received   INTEGER,
            read            INTEGER DEFAULT 0,
            flagged         INTEGER DEFAULT 0,
            deleted         INTEGER DEFAULT 0,
            conversation_id INTEGER,
            size            INTEGER
        );
        """
    )
    # 2 mailboxes
    conn.executemany(
        "INSERT INTO mailboxes (ROWID, url) VALUES (?, ?)",
        [
            (1, "imap://tyler@me.com/INBOX"),
            (2, "imap://tyler@me.com/Sent"),
        ],
    )
    # Lookup tables
    conn.executemany(
        "INSERT INTO subjects (ROWID, subject) VALUES (?, ?)",
        [
            (1, "Hello world"),
            (2, "Order confirmation"),
            (3, "Re: project update"),
        ],
    )
    conn.executemany(
        "INSERT INTO addresses (ROWID, address) VALUES (?, ?)",
        [
            (1, "friend@example.com"),
            (2, "noreply@store.example"),
        ],
    )
    # 4 messages: 2 in inbox (1 unread, 1 read), 1 in sent, 1 deleted in inbox
    epoch_now = 1_750_000_000
    conn.executemany(
        """
        INSERT INTO messages
            (ROWID, message_id, mailbox, subject, sender,
             date_sent, date_received, read, flagged, deleted,
             conversation_id, size)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (1, "<a@example.com>", 1, 1, 1, epoch_now,     epoch_now,     0, 0, 0, 1001, 1024),
            (2, "<b@example.com>", 1, 2, 2, epoch_now - 60, epoch_now - 60, 1, 0, 0, 1002, 2048),
            (3, "<c@example.com>", 2, 3, 1, epoch_now - 120, epoch_now - 120, 1, 1, 0, 1003, 512),
            (4, "<d@example.com>", 1, 1, 2, epoch_now - 180, epoch_now - 180, 0, 0, 1, 1004, 768),
        ],
    )
    conn.commit()
    conn.close()


@pytest.fixture
def synthetic_index(tmp_path: Path) -> Path:
    """Return a path to a freshly-built synthetic Envelope Index."""
    index_path = tmp_path / "Envelope Index"
    _build_synthetic_envelope_index(index_path)
    return index_path


@pytest.fixture
def synthetic_mail_root(tmp_path: Path) -> Path:
    """Return a path that mimics ``~/Library/Mail/`` with a V10 dir + index."""
    mail_root = tmp_path / "Mail"
    v10 = mail_root / "V10" / "MailData"
    v10.mkdir(parents=True)
    _build_synthetic_envelope_index(v10 / "Envelope Index")
    # Add a stale V8 to confirm newest-wins selection
    v8 = mail_root / "V8" / "MailData"
    v8.mkdir(parents=True)
    _build_synthetic_envelope_index(v8 / "Envelope Index")
    return mail_root


# ── Path resolution ─────────────────────────────────────────────────────


class TestFindEnvelopeIndexPath:
    def test_picks_newest_v_directory(self, synthetic_mail_root: Path):
        path = find_envelope_index_path(synthetic_mail_root)
        assert path.parent.parent.name == "V10"

    def test_missing_root_raises(self, tmp_path: Path):
        with pytest.raises(EnvelopeIndexNotFound):
            find_envelope_index_path(tmp_path / "nope")

    def test_root_with_no_v_dirs_raises(self, tmp_path: Path):
        (tmp_path / "RandomFolder").mkdir()
        with pytest.raises(EnvelopeIndexNotFound):
            find_envelope_index_path(tmp_path)


# ── Reader ──────────────────────────────────────────────────────────────


class TestAppleNativeReader:
    async def test_lists_mailboxes_with_counts(self, synthetic_index: Path):
        async with AppleNativeReader(synthetic_index) as reader:
            mailboxes = await reader.list_mailboxes()

        assert len(mailboxes) == 2
        by_url = {m.url: m for m in mailboxes}
        inbox = by_url["imap://tyler@me.com/INBOX"]
        sent = by_url["imap://tyler@me.com/Sent"]
        # Inbox has 3 messages but 1 is deleted → 2 non-deleted, 1 unread
        assert inbox.total_count == 2
        assert inbox.unread_count == 1
        assert sent.total_count == 1
        assert sent.unread_count == 0

    async def test_recent_messages_excludes_deleted_by_default(
        self,
        synthetic_index: Path,
    ):
        async with AppleNativeReader(synthetic_index) as reader:
            messages = await reader.recent_messages(limit=10)

        assert len(messages) == 3
        assert all(m.deleted is False for m in messages)
        # Ordered newest first
        assert messages[0].rowid == 1
        assert messages[0].subject == "Hello world"
        assert messages[0].sender == "friend@example.com"

    async def test_recent_messages_can_include_deleted(self, synthetic_index: Path):
        async with AppleNativeReader(synthetic_index) as reader:
            messages = await reader.recent_messages(
                limit=10,
                include_deleted=True,
            )
        assert len(messages) == 4

    async def test_filter_by_mailbox(self, synthetic_index: Path):
        async with AppleNativeReader(synthetic_index) as reader:
            sent_only = await reader.recent_messages(limit=10, mailbox_rowid=2)
        assert len(sent_only) == 1
        assert sent_only[0].rowid == 3
        assert sent_only[0].flagged is True

    async def test_date_conversion(self, synthetic_index: Path):
        async with AppleNativeReader(synthetic_index) as reader:
            messages = await reader.recent_messages(limit=1)
        msg = messages[0]
        assert isinstance(msg.date_received, datetime)
        assert msg.date_received.tzinfo is UTC

    async def test_schema_mismatch_fails_loud(self, tmp_path: Path):
        """A messages table missing required columns raises EnvelopeIndexSchemaMismatch."""
        path = tmp_path / "Envelope Index"
        conn = sqlite3.connect(path)
        # Intentionally minimal — missing most required columns
        conn.executescript(
            "CREATE TABLE messages (ROWID INTEGER PRIMARY KEY, message_id TEXT);"
        )
        conn.commit()
        conn.close()

        with pytest.raises(EnvelopeIndexSchemaMismatch) as exc_info:
            async with AppleNativeReader(path):
                pass
        assert "mailbox" in str(exc_info.value)  # one of the missing columns

    async def test_schema_mismatch_closes_aiosqlite_connection(
        self, tmp_path: Path
    ) -> None:
        """Regression test for Personal-Assistant-89p.

        When ``__aenter__`` raises after the aiosqlite connection was opened
        (e.g. ``_verify_schema()`` raises ``EnvelopeIndexSchemaMismatch``),
        the reader MUST close the connection itself. Python only calls
        ``__aexit__`` when ``__aenter__`` returns successfully — so the
        cleanup has to live inside ``__aenter__`` itself.

        Without the fix, the aiosqlite worker thread leaks and the python
        process won't exit cleanly post-test (pytest hangs for minutes).

        We verify by:
          1. Triggering a schema mismatch (so ``__aenter__`` raises).
          2. Asserting ``reader._conn`` is None (was set to None in cleanup).
          3. Confirming subsequent ``async with`` cycles still work — i.e.
             we didn't break the happy path.
        """
        # Build a bad index (schema mismatch).
        bad_path = tmp_path / "bad-Envelope Index"
        bad_conn = sqlite3.connect(bad_path)
        bad_conn.executescript(
            "CREATE TABLE messages (ROWID INTEGER PRIMARY KEY, message_id TEXT);"
        )
        bad_conn.commit()
        bad_conn.close()

        reader = AppleNativeReader(bad_path)
        with pytest.raises(EnvelopeIndexSchemaMismatch):
            async with reader:
                pass  # __aenter__ raises before we get here

        # The fix: __aenter__ cleans up its own connection on failure.
        # If this assertion fails, the aiosqlite thread is leaked and
        # the 89p hang is back.
        assert reader._conn is None, (
            "AppleNativeReader.__aenter__ leaked its aiosqlite connection "
            "after schema verification failed (Personal-Assistant-89p regression)"
        )

        # Sanity: the happy path still works after a failed enter.
        good_path = tmp_path / "good-Envelope Index"
        _build_synthetic_envelope_index(good_path)
        async with AppleNativeReader(good_path) as good_reader:
            mailboxes = await good_reader.list_mailboxes()
        assert len(mailboxes) == 2


# ── Helpers ──────────────────────────────────────────────────────────────


class TestEpochToDatetime:
    def test_none_returns_none(self):
        assert _epoch_to_datetime(None) is None

    def test_zero_returns_none(self):
        assert _epoch_to_datetime(0) is None

    def test_valid_epoch_returns_utc_datetime(self):
        result = _epoch_to_datetime(1_750_000_000)
        assert result is not None
        assert result.tzinfo is UTC

    def test_invalid_returns_none(self):
        assert _epoch_to_datetime(10**20) is None  # overflow
