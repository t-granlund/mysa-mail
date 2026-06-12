"""Tests for CalDAV calendar briefing loader."""

from datetime import UTC, date, datetime

from mysa_mail.briefing.loaders.calendar_caldav import CalDAVCalendarLoader
from mysa_mail.services.caldav_client import CalDAVCalendar, CalDAVEvent


class FakeCalDAVClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, datetime | None, datetime | None]] = []

    async def list_calendars(self) -> list[CalDAVCalendar]:
        return [
            CalDAVCalendar(href="/personal/", name="Personal"),
            CalDAVCalendar(href="/family/", name="Family"),
            CalDAVCalendar(href="/work/", name="Work"),
        ]

    async def get_events(
        self,
        calendar_href: str,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[CalDAVEvent]:
        self.calls.append((calendar_href, start, end))
        if calendar_href == "/family/":
            return [
                CalDAVEvent(
                    uid="family1",
                    summary="School pickup",
                    location="School",
                    start=datetime(2026, 4, 30, 20, 0, tzinfo=UTC),
                    end=datetime(2026, 4, 30, 20, 30, tzinfo=UTC),
                )
            ]
        if calendar_href == "/personal/":
            return [CalDAVEvent(uid="bad", summary="No start")]
        return [
            CalDAVEvent(
                uid="work1",
                summary="Work thing",
                start=datetime(2026, 4, 30, 15, 0, tzinfo=UTC),
                end=datetime(2026, 4, 30, 16, 0, tzinfo=UTC),
            )
        ]


async def test_caldav_calendar_loader_maps_events_and_skips_invalid() -> None:
    """Loader maps CalDAV events into provider-neutral briefing events."""
    client = FakeCalDAVClient()

    events = await CalDAVCalendarLoader(
        client,
        allowed_calendar_names={"Personal", "Family"},
    )(date(2026, 4, 30), date(2026, 5, 2))

    assert [call[0] for call in client.calls] == ["/personal/", "/family/"]
    assert len(events) == 1
    event = events[0]
    assert event.uid == "family1"
    assert event.title == "School pickup"
    assert event.calendar_name == "Family"
    assert event.calendar_type == "family"
    assert event.location == "School"
    assert event.source == "caldav"
    assert client.calls[0][1] == datetime(2026, 4, 30, tzinfo=UTC)
    assert client.calls[0][2] == datetime(2026, 5, 2, tzinfo=UTC)
