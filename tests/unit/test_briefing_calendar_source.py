"""Tests for Calendar briefing source."""

from datetime import UTC, date, datetime, timedelta

from mysa_mail.briefing import BriefingSlot
from mysa_mail.briefing.sources.calendar import (
    BriefingCalendarEvent,
    CalendarBriefingSource,
    all_day_event,
    detect_conflicts,
)


def _event(
    uid: str,
    title: str,
    start_hour: int,
    end_hour: int,
    *,
    day: date = date(2026, 4, 30),
    calendar_name: str = "Personal",
    calendar_type: str = "personal",
) -> BriefingCalendarEvent:
    return BriefingCalendarEvent(
        uid=uid,
        title=title,
        start=datetime(day.year, day.month, day.day, start_hour, 0, tzinfo=UTC),
        end=datetime(day.year, day.month, day.day, end_hour, 0, tzinfo=UTC),
        calendar_name=calendar_name,
        calendar_type=calendar_type,
    )


def test_detect_conflicts_ignores_all_day() -> None:
    """Only overlapping timed events create conflicts."""
    events = [
        all_day_event(
            uid="all-day",
            title="School closed",
            event_date=date(2026, 4, 30),
            calendar_name="Family",
        ),
        _event("a", "First", 9, 10),
        _event("b", "Second", 9, 11),
        _event("c", "Later", 12, 13),
    ]

    conflicts = detect_conflicts(events)

    assert len(conflicts) == 1
    assert conflicts[0][0].uid == "a"
    assert conflicts[0][1].uid == "b"


async def test_calendar_source_builds_today_and_conflict_sections() -> None:
    """Morning briefing includes today's events and conflicts."""

    async def loader(start: date, end: date) -> list[BriefingCalendarEvent]:
        assert start == date(2026, 4, 30)
        assert end == date(2026, 5, 2)
        return [
            _event("a", "Standup", 9, 10),
            _event("b", "Vendor sync", 9, 11, calendar_type="family", calendar_name="Family"),
            _event("tomorrow", "Tomorrow thing", 14, 15, day=date(2026, 5, 1)),
        ]

    result = await CalendarBriefingSource(loader).collect(
        briefing_date=date(2026, 4, 30),
        slot=BriefingSlot.MORNING,
    )

    assert [section.id for section in result.sections] == [
        "calendar_conflicts",
        "calendar_today",
    ]
    assert result.sections[0].items[0].priority.value == "high"
    assert result.sections[1].items[1].priority.value == "medium"
    assert result.metadata["tomorrow_count"] == 1


async def test_evening_briefing_includes_tomorrow_lookahead() -> None:
    """Evening briefing shows tomorrow's events."""

    async def loader(start: date, end: date) -> list[BriefingCalendarEvent]:
        return [_event("tomorrow", "Dentist", 10, 11, day=date(2026, 5, 1))]

    result = await CalendarBriefingSource(loader).collect(
        briefing_date=date(2026, 4, 30),
        slot=BriefingSlot.EVENING,
    )

    assert [section.id for section in result.sections] == ["calendar_tomorrow"]
    assert result.sections[0].items[0].headline == "10:00 AM–11:00 AM: Dentist"


async def test_calendar_allowlist_filters_by_name() -> None:
    """Calendar allowlist prevents accidental work-calendar bleed."""

    async def loader(start: date, end: date) -> list[BriefingCalendarEvent]:
        return [
            _event("personal", "Dinner", 18, 19, calendar_name="Personal"),
            _event("work", "Work meeting", 13, 14, calendar_name="Work"),
        ]

    result = await CalendarBriefingSource(
        loader,
        allowed_calendar_names={"Personal"},
    ).collect(
        briefing_date=date(2026, 4, 30),
        slot=BriefingSlot.MORNING,
    )

    assert len(result.sections) == 1
    assert result.sections[0].items[0].headline.endswith("Dinner")
    assert "Work" not in str(result.model_dump())
