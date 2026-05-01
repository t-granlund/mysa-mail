"""Tests for Reminders briefing source grouping."""

from datetime import UTC, date, datetime

from mysa_mail.briefing import BriefingSlot
from mysa_mail.briefing.sources.reminders import RemindersBriefingSource
from mysa_mail.services.caldav_todo import CalDAVTodo


async def test_reminders_group_by_due_window() -> None:
    """Overdue/today/soon sections are produced from active reminders."""

    async def loader() -> list[CalDAVTodo]:
        return [
            CalDAVTodo(
                uid="overdue",
                summary="Overdue thing",
                due=datetime(2026, 4, 29, 12, tzinfo=UTC),
                priority=1,
            ),
            CalDAVTodo(
                uid="today",
                summary="Today thing",
                due=datetime(2026, 4, 30, 18, tzinfo=UTC),
                priority=5,
            ),
            CalDAVTodo(
                uid="soon",
                summary="Soon thing",
                due=datetime(2026, 5, 2, 9, tzinfo=UTC),
            ),
            CalDAVTodo(
                uid="done",
                summary="Completed thing",
                status="COMPLETED",
                due=datetime(2026, 4, 30, 9, tzinfo=UTC),
            ),
        ]

    result = await RemindersBriefingSource(loader).collect(
        briefing_date=date(2026, 4, 30),
        slot=BriefingSlot.MORNING,
    )

    assert [s.id for s in result.sections] == [
        "reminders_overdue",
        "reminders_today",
        "reminders_soon",
    ]
    assert result.sections[0].items[0].headline == "Overdue thing"
    assert result.sections[0].items[0].priority.value == "high"
    assert result.sections[1].items[0].metadata["priority_label"] == "medium"


async def test_reminders_ignore_undated_items_for_now() -> None:
    """Undated reminders are intentionally excluded until UX decides where they belong."""

    async def loader() -> list[CalDAVTodo]:
        return [CalDAVTodo(uid="x", summary="No due date")]

    result = await RemindersBriefingSource(loader).collect(
        briefing_date=date(2026, 4, 30),
        slot=BriefingSlot.MORNING,
    )

    assert result.sections == []
