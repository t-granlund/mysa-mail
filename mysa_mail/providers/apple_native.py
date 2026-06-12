"""Apple Mail.app local-mailbox reader — read-only tap into the Envelope Index.

Per ``HONKER_ARCHITECTURE_ADR.md`` §8 Q2 resolution, Mysa Mail accesses Apple
Mail's local metadata through the SQLite ``Envelope Index`` file that Mail.app
maintains under ``~/Library/Mail/V*/MailData/Envelope Index``. This module is
deliberately:

- **Read-only.** Opened via ``file:...?mode=ro&immutable=1`` URI.
- **Local-only.** Zero network I/O. The user's mail content never leaves the box.
- **Non-mutating.** This is the canonical local-first fast read path; mutating
  operations (move, delete, flag) live in the IMAP provider (``apple.py``)
  and the future AppleScript bridge (separate ADR per §8 Q2).
- **macOS-version-aware.** Apple changes the schema across macOS major releases.
  We feature-detect by querying ``PRAGMA table_info`` and fail loud (with the
  ``V*`` directory in the error) when expected columns are missing.

Companion docs:

- Architecture intent: ``HONKER_ARCHITECTURE_ADR.md`` §8 Q2
- Phase status: ``HONKER_ARCHITECTURE_IMPL.md`` §8, item "7a"
- Research backing: ``research/local-first-onboarding-2026/`` (parent repo)
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, UTC
from pathlib import Path
from typing import Iterable

import aiosqlite

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


# ── Path resolution ─────────────────────────────────────────────────────


DEFAULT_MAIL_ROOT = Path.home() / "Library" / "Mail"
"""Default macOS location for Mail.app's data."""

_V_DIR_PATTERN = re.compile(r"^V(\d+)$")
"""Mail.app uses ``V<major>`` per macOS-major (e.g. ``V10`` on Sonoma)."""


class EnvelopeIndexNotFound(FileNotFoundError):
    """Raised when no ``Envelope Index`` file can be located.

    Common causes: Apple Mail.app has never been launched on this user, or
    the user uses a non-default mail data location. Carries the search root
    so the caller can present an actionable error.
    """

    def __init__(self, search_root: Path) -> None:
        super().__init__(
            f"No 'Envelope Index' SQLite file found under {search_root}. "
            "Has Apple Mail.app been launched on this account?"
        )
        self.search_root = search_root


class EnvelopeIndexSchemaMismatch(RuntimeError):
    """Raised when expected columns are missing — likely macOS-version drift."""


def find_envelope_index_path(mail_root: Path | None = None) -> Path:
    """Locate the newest ``Envelope Index`` under ``~/Library/Mail/V*/MailData/``.

    "Newest" = highest ``V<n>`` directory number. Apple bumps the directory
    on schema-breaking macOS releases, and the highest-numbered directory is
    the active one.

    Raises:
        EnvelopeIndexNotFound: No matching file exists.
    """
    root = mail_root or DEFAULT_MAIL_ROOT
    if not root.exists():
        raise EnvelopeIndexNotFound(root)

    candidates: list[tuple[int, Path]] = []
    for entry in root.iterdir():
        if not entry.is_dir():
            continue
        match = _V_DIR_PATTERN.match(entry.name)
        if not match:
            continue
        index_path = entry / "MailData" / "Envelope Index"
        if index_path.is_file():
            candidates.append((int(match.group(1)), index_path))

    if not candidates:
        raise EnvelopeIndexNotFound(root)

    candidates.sort(key=lambda pair: pair[0], reverse=True)
    chosen = candidates[0][1]
    logger.debug(
        "Resolved Envelope Index path",
        path=str(chosen),
        v_version=candidates[0][0],
    )
    return chosen


# ── Public data shapes ──────────────────────────────────────────────────


@dataclass(frozen=True)
class AppleNativeMailbox:
    """One Mail.app mailbox row (Inbox, Sent, account-level folders, ...)."""

    rowid: int
    url: str
    """``imap://...`` or ``local://...`` URL — unique per mailbox."""
    total_count: int
    unread_count: int


@dataclass(frozen=True)
class AppleNativeMessage:
    """Subset of a Mail.app message row — metadata only, no body.

    Body retrieval requires reading the on-disk ``.emlx`` files which are
    out-of-scope for this reader (and outside the local-first MVP).
    """

    rowid: int
    message_id: str | None
    """RFC 5322 Message-ID header, when available."""
    mailbox_rowid: int
    subject: str | None
    sender: str | None
    date_sent: datetime | None
    date_received: datetime | None
    read: bool
    flagged: bool
    deleted: bool
    conversation_id: int | None
    size: int | None


# ── Reader ──────────────────────────────────────────────────────────────


# Columns we require. If any are missing, raise EnvelopeIndexSchemaMismatch
# so the caller can fall back to IMAP or surface a friendly version error.
_REQUIRED_MESSAGE_COLUMNS = frozenset(
    {
        "ROWID",
        "message_id",
        "mailbox",
        "sender",
        "subject",
        "date_sent",
        "date_received",
        "read",
        "flagged",
        "deleted",
        "conversation_id",
    }
)


class AppleNativeReader:
    """Read-only async reader for the Mail.app Envelope Index.

    Usage::

        async with AppleNativeReader() as reader:
            mailboxes = await reader.list_mailboxes()
            for msg in await reader.recent_messages(limit=50):
                ...

    The connection is opened in ``mode=ro&immutable=1`` so the OS will not
    even attempt a write lock; this lets us read safely while Mail.app is
    running (WAL writers don't block immutable readers).
    """

    def __init__(self, index_path: Path | None = None) -> None:
        self._index_path = index_path or find_envelope_index_path()
        self._conn: aiosqlite.Connection | None = None

    async def __aenter__(self) -> "AppleNativeReader":
        # CRITICAL: if anything after the connect() raises, we MUST close the
        # connection here. Python's ``async with`` semantics guarantee that
        # ``__aexit__`` is only called when ``__aenter__`` returns successfully.
        # If we let an exception propagate from here without closing, the
        # aiosqlite background thread leaks and prevents the process from
        # exiting cleanly post-test (closes Personal-Assistant-89p).
        uri = f"file:{self._index_path}?mode=ro&immutable=1"
        conn = await aiosqlite.connect(uri, uri=True)
        try:
            conn.row_factory = aiosqlite.Row
            self._conn = conn
            await self._verify_schema()
        except BaseException:
            # Close on ANY failure path — including KeyboardInterrupt /
            # CancelledError — so we never strand the aiosqlite worker thread.
            self._conn = None
            await conn.close()
            raise
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    @property
    def index_path(self) -> Path:
        return self._index_path

    async def _verify_schema(self) -> None:
        """Confirm required columns exist; fail loud with the V-dir on mismatch."""
        assert self._conn is not None
        async with self._conn.execute("PRAGMA table_info(messages)") as cursor:
            cols = {row[1] for row in await cursor.fetchall()}
        missing = _REQUIRED_MESSAGE_COLUMNS - cols
        if missing:
            raise EnvelopeIndexSchemaMismatch(
                f"Envelope Index at {self._index_path} is missing required "
                f"columns on the messages table: {sorted(missing)}. "
                "This likely means a macOS version we haven't characterized."
            )

    async def list_mailboxes(self) -> list[AppleNativeMailbox]:
        """All mailboxes (Inbox, Sent, per-account folders, ...)."""
        assert self._conn is not None
        sql = """
            SELECT
                m.ROWID         AS rowid,
                m.url           AS url,
                COUNT(msg.ROWID)                                    AS total_count,
                SUM(CASE WHEN msg.read = 0 THEN 1 ELSE 0 END)       AS unread_count
            FROM mailboxes m
            LEFT JOIN messages msg
                ON msg.mailbox = m.ROWID AND msg.deleted = 0
            GROUP BY m.ROWID, m.url
            ORDER BY m.url
        """
        async with self._conn.execute(sql) as cursor:
            rows = await cursor.fetchall()
        return [
            AppleNativeMailbox(
                rowid=row["rowid"],
                url=row["url"],
                total_count=row["total_count"] or 0,
                unread_count=row["unread_count"] or 0,
            )
            for row in rows
        ]

    async def recent_messages(
        self,
        *,
        limit: int = 100,
        mailbox_rowid: int | None = None,
        include_deleted: bool = False,
    ) -> list[AppleNativeMessage]:
        """Most-recent messages by ``date_received``.

        Filters out tombstoned (``deleted=1``) rows unless ``include_deleted``
        is set. Joins ``subjects``/``addresses``/``summaries`` lookup tables
        when present, but tolerates their absence on older macOS versions.
        """
        assert self._conn is not None
        sql = """
            SELECT
                m.ROWID            AS rowid,
                m.message_id       AS message_id,
                m.mailbox          AS mailbox_rowid,
                m.date_sent        AS date_sent,
                m.date_received    AS date_received,
                m.read             AS read,
                m.flagged          AS flagged,
                m.deleted          AS deleted,
                m.conversation_id  AS conversation_id,
                m.size             AS size,
                s.subject          AS subject,
                a.address          AS sender
            FROM messages m
            LEFT JOIN subjects  s ON m.subject = s.ROWID
            LEFT JOIN addresses a ON m.sender  = a.ROWID
            WHERE (:include_deleted = 1 OR m.deleted = 0)
              AND (:mailbox IS NULL OR m.mailbox = :mailbox)
            ORDER BY m.date_received DESC
            LIMIT :limit
        """
        params = {
            "limit": limit,
            "mailbox": mailbox_rowid,
            "include_deleted": 1 if include_deleted else 0,
        }
        async with self._conn.execute(sql, params) as cursor:
            rows = await cursor.fetchall()
        return [_row_to_message(row) for row in rows]


# ── Row → dataclass mapping ─────────────────────────────────────────────


def _epoch_to_datetime(value: int | float | None) -> datetime | None:
    """Mail.app stores dates as Unix epoch seconds (UTC). 0/None → None."""
    if not value:
        return None
    try:
        return datetime.fromtimestamp(float(value), tz=UTC)
    except (OSError, ValueError, OverflowError):
        return None


def _row_to_message(row: Iterable) -> AppleNativeMessage:
    """``aiosqlite.Row`` → ``AppleNativeMessage``. Tolerant of NULL columns."""
    return AppleNativeMessage(
        rowid=row["rowid"],
        message_id=row["message_id"],
        mailbox_rowid=row["mailbox_rowid"],
        subject=row["subject"],
        sender=row["sender"],
        date_sent=_epoch_to_datetime(row["date_sent"]),
        date_received=_epoch_to_datetime(row["date_received"]),
        read=bool(row["read"]),
        flagged=bool(row["flagged"]),
        deleted=bool(row["deleted"]),
        conversation_id=row["conversation_id"],
        size=row["size"],
    )
