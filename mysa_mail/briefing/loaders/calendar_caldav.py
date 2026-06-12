"""CalDAV calendar loader for briefing calendar events.

Adapts the existing ``CalDAVClient`` event API into provider-neutral
``BriefingCalendarEvent`` objects used by ``CalendarBriefingSource``.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from typing import Protocol

from mysa_mail.briefing.sources.calendar import BriefingCalendarEvent
from mysa_mail.services.caldav_client import CalDAVCalendar, CalDAVEvent


class CalDAVCalendarClient(Protocol):
    """Subset of CalDAVClient needed by the briefing loader."""

    async def list_calendars(self) -> list[CalDAVCalendar]: ...

    async def get_events(
        self,
        calendar_href: str,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[CalDAVEvent]: ...


@dataclass(frozen=True)
class CalDAVCalendarLoader:
    """Load briefing events from CalDAV calendars."""

    client: CalDAVCalendarClient
    allowed_calendar_names: set[str] | None = None

    async def __call__(self, start: date, end: date) -> list[BriefingCalendarEvent]:
        calendars = await self.client.list_calendars()
        events: list[BriefingCalendarEvent] = []
        start_dt = datetime.combine(start, time.min, tzinfo=UTC)
        end_dt = datetime.combine(end, time.min, tzinfo=UTC)

        for calendar in calendars:
            if not self._allowed(calendar):
                continue
            for event in await self.client.get_events(calendar.href, start=start_dt, end=end_dt):
                if converted := _convert_event(event, calendar):
                    events.append(converted)
        return events

    def _allowed(self, calendar: CalDAVCalendar) -> bool:
        if self.allowed_calendar_names is None:
            return True
        return calendar.name in self.allowed_calendar_names


def _convert_event(
    event: CalDAVEvent,
    calendar: CalDAVCalendar,
) -> BriefingCalendarEvent | None:
    if event.start is None or event.end is None:
        return None
    return BriefingCalendarEvent(
        uid=event.uid,
        title=event.summary or "Untitled event",
        start=_as_utc(event.start),
        end=_as_utc(event.end),
        calendar_name=calendar.name,
        location=event.location or None,
        all_day=event.all_day,
        calendar_type=_calendar_type(calendar.name),
        source="caldav",
    )


def _calendar_type(name: str) -> str:
    lowered = name.lower()
    if "family" in lowered or "household" in lowered:
        return "family"
    if "work" in lowered or "office" in lowered:
        return "work"
    return "personal"


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
