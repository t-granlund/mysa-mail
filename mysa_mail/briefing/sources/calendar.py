"""Calendar briefing source.

Transforms calendar events into briefing sections. The source accepts an
injected loader so we can reuse it with CalDAV, Graph, or fixtures without
welding provider logic to presentation logic like a gremlin.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from itertools import pairwise
from typing import Any

from mysa_mail.briefing.models import (
    BriefingItem,
    BriefingPriority,
    BriefingSection,
    BriefingSlot,
    BriefingSourceResult,
)
from mysa_mail.briefing.protocol import BriefingSource


@dataclass(frozen=True)
class BriefingCalendarEvent:
    """Provider-neutral calendar event shape for briefings."""

    uid: str
    title: str
    start: datetime
    end: datetime
    calendar_name: str
    location: str | None = None
    all_day: bool = False
    calendar_type: str = "personal"  # personal, family, outlook, other
    source: str = "calendar"


CalendarEventLoader = Callable[[date, date], Awaitable[list[BriefingCalendarEvent]]]


class CalendarBriefingSource(BriefingSource):
    """Build calendar sections for today/tomorrow and conflict alerts."""

    def __init__(
        self,
        loader: CalendarEventLoader,
        *,
        allowed_calendar_names: set[str] | None = None,
    ) -> None:
        self._loader = loader
        self.allowed_calendar_names = allowed_calendar_names

    @property
    def name(self) -> str:
        return "calendar"

    async def collect(
        self,
        *,
        briefing_date: date,
        slot: BriefingSlot,
        context: dict[str, Any] | None = None,
    ) -> BriefingSourceResult:
        del context
        start = briefing_date
        end = briefing_date + timedelta(days=2)
        events = [event for event in await self._loader(start, end) if self._is_allowed(event)]
        today = _events_on(events, briefing_date)
        tomorrow = _events_on(events, briefing_date + timedelta(days=1))
        conflicts = detect_conflicts(today)

        sections = []
        if conflicts:
            sections.append(_conflict_section(conflicts))
        if today:
            sections.append(_events_section("calendar_today", "Calendar & Schedule", "📅", today))
        if slot == BriefingSlot.EVENING and tomorrow:
            sections.append(
                _events_section("calendar_tomorrow", "Tomorrow Lookahead", "🔭", tomorrow)
            )

        return BriefingSourceResult(
            source_name=self.name,
            sections=sections,
            metadata={
                "today_count": len(today),
                "tomorrow_count": len(tomorrow),
                "conflict_count": len(conflicts),
            },
        )

    def _is_allowed(self, event: BriefingCalendarEvent) -> bool:
        if self.allowed_calendar_names is None:
            return True
        return event.calendar_name in self.allowed_calendar_names


def detect_conflicts(
    events: list[BriefingCalendarEvent],
) -> list[tuple[BriefingCalendarEvent, BriefingCalendarEvent]]:
    """Detect overlapping non-all-day events."""
    timed = sorted(
        [event for event in events if not event.all_day],
        key=lambda event: event.start,
    )
    conflicts = []
    for prev, current in pairwise(timed):
        if current.start < prev.end:
            conflicts.append((prev, current))
    return conflicts


def _events_on(events: list[BriefingCalendarEvent], target: date) -> list[BriefingCalendarEvent]:
    return sorted(
        [event for event in events if event.start.date() == target],
        key=lambda event: (event.start, event.title.lower()),
    )


def _events_section(
    section_id: str,
    title: str,
    icon: str,
    events: list[BriefingCalendarEvent],
) -> BriefingSection:
    return BriefingSection(
        id=section_id,
        title=title,
        icon=icon,
        items=[_event_item(event) for event in events],
    )


def _event_item(event: BriefingCalendarEvent) -> BriefingItem:
    when = "All day" if event.all_day else f"{_fmt_time(event.start)}–{_fmt_time(event.end)}"
    location = f" · {event.location}" if event.location else ""
    family = event.calendar_type == "family"
    return BriefingItem(
        headline=f"{when}: {event.title}",
        summary=f"{event.calendar_name}{location}",
        why_it_matters=(
            "Family calendar events can affect household planning."
            if family
            else "This event affects today's schedule and available focus blocks."
        ),
        priority=BriefingPriority.MEDIUM if family else BriefingPriority.LOW,
        metadata={
            "uid": event.uid,
            "calendar_name": event.calendar_name,
            "calendar_type": event.calendar_type,
            "start": event.start.isoformat(),
            "end": event.end.isoformat(),
            "all_day": event.all_day,
            "location": event.location,
            "source": event.source,
        },
    )


def _conflict_section(
    conflicts: list[tuple[BriefingCalendarEvent, BriefingCalendarEvent]],
) -> BriefingSection:
    return BriefingSection(
        id="calendar_conflicts",
        title="Schedule Conflicts",
        icon="⚠️",
        items=[_conflict_item(left, right) for left, right in conflicts],
    )


def _conflict_item(
    left: BriefingCalendarEvent,
    right: BriefingCalendarEvent,
) -> BriefingItem:
    left_window = f"{_fmt_time(left.start)}–{_fmt_time(left.end)}"
    right_window = f"{_fmt_time(right.start)}–{_fmt_time(right.end)}"
    return BriefingItem(
        headline=f"{left.title} overlaps {right.title}",
        summary=f"{left_window} conflicts with {right_window}",
        why_it_matters=(
            "Conflicts create timing pressure and need a decision "
            "before the day gets away from you."
        ),
        recommended_action="Move, delegate, or confirm which event wins.",
        priority=BriefingPriority.HIGH,
        metadata={"left_uid": left.uid, "right_uid": right.uid},
    )


def _fmt_time(value: datetime) -> str:
    local = value if value.tzinfo else value.replace(tzinfo=UTC)
    # Cross-platform-ish no-leading-zero formatting without %-I Windows weirdness.
    formatted = local.strftime("%I:%M %p")
    return formatted.lstrip("0")


def all_day_event(
    *,
    uid: str,
    title: str,
    event_date: date,
    calendar_name: str,
    calendar_type: str = "personal",
) -> BriefingCalendarEvent:
    """Convenience factory for all-day fixture/events."""
    start = datetime.combine(event_date, time.min, tzinfo=UTC)
    end = start + timedelta(days=1)
    return BriefingCalendarEvent(
        uid=uid,
        title=title,
        start=start,
        end=end,
        calendar_name=calendar_name,
        all_day=True,
        calendar_type=calendar_type,
    )
