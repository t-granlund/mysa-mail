"""Tests for briefing-grade CalDAV VTODO parsing."""

from datetime import UTC, datetime

from mysa_mail.services.caldav_todo import parse_ical_datetime, parse_vtodos, unfold_ical_lines


def test_parse_vtodo_basic_fields() -> None:
    """Common iCloud reminder fields parse into CalDAVTodo."""
    payload = """
BEGIN:VCALENDAR
BEGIN:VTODO
UID:abc123
SUMMARY:Pay utility bill
DESCRIPTION:Due before late fee
DUE:20260430T150000Z
PRIORITY:1
STATUS:NEEDS-ACTION
END:VTODO
END:VCALENDAR
"""

    todos = parse_vtodos(payload, list_name="Personal")

    assert len(todos) == 1
    todo = todos[0]
    assert todo.uid == "abc123"
    assert todo.summary == "Pay utility bill"
    assert todo.description == "Due before late fee"
    assert todo.due == datetime(2026, 4, 30, 15, 0, tzinfo=UTC)
    assert todo.priority_label == "high"
    assert todo.list_name == "Personal"
    assert todo.is_completed is False


def test_parse_completed_vtodo() -> None:
    """Completed reminders are detectable."""
    payload = """
BEGIN:VCALENDAR
BEGIN:VTODO
UID:done1
SUMMARY:Done thing
STATUS:COMPLETED
COMPLETED:20260429T120000Z
END:VTODO
END:VCALENDAR
"""

    todo = parse_vtodos(payload)[0]

    assert todo.is_completed is True
    assert todo.completed_at == datetime(2026, 4, 29, 12, 0, tzinfo=UTC)


def test_parse_ical_date_only() -> None:
    """All-day DATE values parse as UTC midnight."""
    assert parse_ical_datetime("20260430") == datetime(2026, 4, 30, tzinfo=UTC)


def test_unfold_ical_lines() -> None:
    """Folded iCalendar lines are joined."""
    assert unfold_ical_lines("SUMMARY:Hello\n world") == "SUMMARY:Helloworld"
