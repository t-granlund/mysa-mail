"""Minimal CalDAV VTODO parsing for iCloud Reminders.

This module is deliberately parser-focused. Network discovery/fetching stays in
CalDAV client land; briefing code can validate VTODO behavior with fixtures
before we touch Tyler's real Reminders. Evidence over vibes, please.
"""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime


@dataclass(frozen=True)
class CalDAVTodo:
    """Briefing-grade representation of an iCalendar VTODO."""

    uid: str
    summary: str
    description: str = ""
    due: datetime | None = None
    priority: int | None = None
    status: str = "NEEDS-ACTION"
    completed_at: datetime | None = None
    list_name: str | None = None
    raw: str = ""

    @property
    def is_completed(self) -> bool:
        """Whether the reminder is done."""
        return self.status.upper() == "COMPLETED" or self.completed_at is not None

    @property
    def priority_label(self) -> str:
        """Human-friendly priority bucket."""
        if self.priority is None or self.priority == 0:
            return "none"
        if self.priority <= 3:
            return "high"
        if self.priority <= 6:
            return "medium"
        return "low"


def parse_vtodos(icalendar: str, *, list_name: str | None = None) -> list[CalDAVTodo]:
    """Parse all VTODO blocks from an iCalendar payload."""
    todos: list[CalDAVTodo] = []
    for match in re.finditer(r"BEGIN:VTODO(.+?)END:VTODO", icalendar, re.DOTALL):
        raw_block = match.group(0)
        body = unfold_ical_lines(match.group(1))
        uid = _prop(body, "UID") or ""
        summary = _prop(body, "SUMMARY") or "Untitled reminder"
        todos.append(
            CalDAVTodo(
                uid=uid,
                summary=summary,
                description=_prop(body, "DESCRIPTION") or "",
                due=parse_ical_datetime(_prop(body, "DUE")),
                priority=_int_or_none(_prop(body, "PRIORITY")),
                status=_prop(body, "STATUS") or "NEEDS-ACTION",
                completed_at=parse_ical_datetime(_prop(body, "COMPLETED")),
                list_name=list_name,
                raw=raw_block,
            )
        )
    return todos


def unfold_ical_lines(value: str) -> str:
    """Unfold RFC 5545 folded lines."""
    return re.sub(r"\r?\n[ \t]", "", value)


def parse_ical_datetime(value: str | None) -> datetime | None:
    """Parse common iCalendar DATE / DATE-TIME values."""
    if not value:
        return None
    raw = value.split(":", 1)[-1].strip()
    try:
        if len(raw) == 8:
            return datetime.strptime(raw, "%Y%m%d").replace(tzinfo=UTC)
        if raw.endswith("Z"):
            return datetime.strptime(raw, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
        return datetime.strptime(raw[:15], "%Y%m%dT%H%M%S").replace(tzinfo=UTC)
    except ValueError:
        return None


def todo_due_date(todo: CalDAVTodo) -> date | None:
    """Return the due date portion for grouping."""
    return todo.due.date() if todo.due else None


def _prop(body: str, name: str) -> str | None:
    pattern = rf"^{name}(?:;[^:]*)?:(.+?)$"
    match = re.search(pattern, body, re.MULTILINE)
    return match.group(1).strip().replace("\\n", "\n") if match else None


def _int_or_none(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None
