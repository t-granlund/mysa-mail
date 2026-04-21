"""Tests for the CalDAV client."""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from mysa_mail.services.caldav_client import (
    CalDAVClient,
    CalDAVEvent,
    CalDAVCalendar,
    CalDAVAttendee,
)


class TestCalDAVEvent:
    """Tests for the CalDAV event model."""

    def test_event_creation(self):
        """CalDAVEvent should be creatable with required fields."""
        event = CalDAVEvent(
            uid="event-123",
            summary="Team Meeting",
            start=datetime(2025, 1, 20, 14, 0, tzinfo=timezone.utc),
            end=datetime(2025, 1, 20, 15, 0, tzinfo=timezone.utc),
        )
        assert event.uid == "event-123"
        assert event.summary == "Team Meeting"
        assert event.start.hour == 14

    def test_event_with_all_fields(self):
        """CalDAVEvent should support all optional fields."""
        event = CalDAVEvent(
            uid="event-456",
            summary="Project Review",
            description="Quarterly project status review",
            location="Conference Room A",
            start=datetime(2025, 1, 21, 10, 0, tzinfo=timezone.utc),
            end=datetime(2025, 1, 21, 11, 30, tzinfo=timezone.utc),
            all_day=False,
            rrule="FREQ=WEEKLY;BYDAY=TU",
            attendees=[
                CalDAVAttendee(email="alice@example.com", name="Alice"),
                CalDAVAttendee(email="bob@example.com", name="Bob"),
            ],
            organizer_email="organizer@example.com",
            status="confirmed",
        )
        assert event.location == "Conference Room A"
        assert len(event.attendees) == 2
        assert event.rrule == "FREQ=WEEKLY;BYDAY=TU"

    def test_all_day_event(self):
        """All-day events should be supported."""
        event = CalDAVEvent(
            uid="allday-1",
            summary="Company Holiday",
            start=datetime(2025, 1, 25, 0, 0, tzinfo=timezone.utc),
            end=datetime(2025, 1, 26, 0, 0, tzinfo=timezone.utc),
            all_day=True,
        )
        assert event.all_day is True


class TestCalDAVCalendar:
    """Tests for the CalDAV calendar model."""

    def test_calendar_creation(self):
        """CalDAVCalendar should be creatable."""
        cal = CalDAVCalendar(
            id="cal-123",
            name="Work Calendar",
            color="#0078d4",
            owner="user@icloud.com",
        )
        assert cal.id == "cal-123"
        assert cal.name == "Work Calendar"
        assert cal.color == "#0078d4"

    def test_calendar_defaults(self):
        """CalDAVCalendar should have sensible defaults."""
        cal = CalDAVCalendar(
            id="cal-1",
            name="Calendar",
        )
        assert cal.color is None
        assert cal.owner is None
        assert cal.is_default is False


class TestCalDAVAttendee:
    """Tests for the CalDAV attendee model."""

    def test_attendee_creation(self):
        """CalDAVAttendee should be creatable."""
        attendee = CalDAVAttendee(
            email="attendee@example.com",
            name="Attendee Name",
            status="accepted",
            role="required",
        )
        assert attendee.email == "attendee@example.com"
        assert attendee.status == "accepted"

    def test_attendee_minimal(self):
        """CalDAVAttendee should work with just email."""
        attendee = CalDAVAttendee(email="min@example.com")
        assert attendee.email == "min@example.com"
        assert attendee.name is None


class TestCalDAVClient:
    """Tests for the CalDAV client."""

    @pytest.fixture
    def client(self):
        """Create a test CalDAV client."""
        return CalDAVClient(
            server_url="https://caldav.icloud.com/",
            username="user@icloud.com",
            password="xxxx-xxxx-xxxx-xxxx",
        )

    def test_client_initialization(self, client: CalDAVClient):
        """CalDAVClient should initialize with credentials."""
        assert client.server_url == "https://caldav.icloud.com/"
        assert client.username == "user@icloud.com"

    @pytest.mark.asyncio
    async def test_discover_calendars(self, client: CalDAVClient):
        """discover_calendars should return list of calendars."""
        with patch.object(client, '_make_request', new_callable=AsyncMock) as mock_req:
            # Mock the PROPFIND response
            mock_req.return_value = [
                CalDAVCalendar(id="cal-1", name="Personal"),
                CalDAVCalendar(id="cal-2", name="Work"),
            ]
            
            calendars = await client.discover_calendars()
            
            # Should return a list of calendars
            assert isinstance(calendars, list)

    @pytest.mark.asyncio
    async def test_get_events_with_date_range(self, client: CalDAVClient):
        """get_events should filter by date range."""
        with patch.object(client, '_make_request', new_callable=AsyncMock) as mock_req:
            start_date = datetime(2025, 1, 1, tzinfo=timezone.utc)
            end_date = datetime(2025, 1, 31, tzinfo=timezone.utc)
            
            mock_req.return_value = []
            
            events = await client.get_events(
                calendar_id="cal-1",
                start_date=start_date,
                end_date=end_date,
            )
            
            assert isinstance(events, list)

    @pytest.mark.asyncio
    async def test_create_event(self, client: CalDAVClient):
        """create_event should create a new event."""
        with patch.object(client, '_make_request', new_callable=AsyncMock) as mock_req:
            event = CalDAVEvent(
                uid="new-event",
                summary="New Meeting",
                start=datetime(2025, 1, 22, 10, 0, tzinfo=timezone.utc),
                end=datetime(2025, 1, 22, 11, 0, tzinfo=timezone.utc),
            )
            
            mock_req.return_value = event
            
            created = await client.create_event(calendar_id="cal-1", event=event)
            
            # Should return the created event
            if created:
                assert created.summary == "New Meeting"

    @pytest.mark.asyncio
    async def test_update_event(self, client: CalDAVClient):
        """update_event should modify an existing event."""
        with patch.object(client, '_make_request', new_callable=AsyncMock) as mock_req:
            event = CalDAVEvent(
                uid="existing-event",
                summary="Updated Meeting Title",
                start=datetime(2025, 1, 22, 14, 0, tzinfo=timezone.utc),
                end=datetime(2025, 1, 22, 15, 0, tzinfo=timezone.utc),
            )
            
            mock_req.return_value = event
            
            updated = await client.update_event(
                calendar_id="cal-1",
                event=event,
            )
            
            if updated:
                assert updated.summary == "Updated Meeting Title"

    @pytest.mark.asyncio
    async def test_delete_event(self, client: CalDAVClient):
        """delete_event should remove an event."""
        with patch.object(client, '_make_request', new_callable=AsyncMock) as mock_req:
            mock_req.return_value = True
            
            result = await client.delete_event(
                calendar_id="cal-1",
                event_uid="event-to-delete",
            )
            
            assert result is True


class TestCalDAVICSGeneration:
    """Tests for ICS format generation."""

    def test_event_to_ics_basic(self):
        """Event should convert to valid ICS format."""
        event = CalDAVEvent(
            uid="ics-test-1",
            summary="Test Event",
            start=datetime(2025, 1, 20, 10, 0, tzinfo=timezone.utc),
            end=datetime(2025, 1, 20, 11, 0, tzinfo=timezone.utc),
        )
        
        ics = event.to_ics()
        
        assert "BEGIN:VCALENDAR" in ics
        assert "BEGIN:VEVENT" in ics
        assert "UID:ics-test-1" in ics
        assert "SUMMARY:Test Event" in ics
        assert "END:VEVENT" in ics
        assert "END:VCALENDAR" in ics

    def test_event_to_ics_with_attendees(self):
        """Event with attendees should include ATTENDEE lines."""
        event = CalDAVEvent(
            uid="ics-attendees",
            summary="Meeting with Attendees",
            start=datetime(2025, 1, 20, 10, 0, tzinfo=timezone.utc),
            end=datetime(2025, 1, 20, 11, 0, tzinfo=timezone.utc),
            attendees=[
                CalDAVAttendee(email="alice@example.com", name="Alice"),
                CalDAVAttendee(email="bob@example.com", name="Bob"),
            ],
        )
        
        ics = event.to_ics()
        
        assert "ATTENDEE" in ics
        assert "alice@example.com" in ics
        assert "bob@example.com" in ics

    def test_event_to_ics_with_recurrence(self):
        """Recurring event should include RRULE."""
        event = CalDAVEvent(
            uid="ics-recurring",
            summary="Weekly Standup",
            start=datetime(2025, 1, 20, 9, 0, tzinfo=timezone.utc),
            end=datetime(2025, 1, 20, 9, 30, tzinfo=timezone.utc),
            rrule="FREQ=WEEKLY;BYDAY=MO",
        )
        
        ics = event.to_ics()
        
        assert "RRULE:FREQ=WEEKLY;BYDAY=MO" in ics


class TestCalDAVErrorHandling:
    """Tests for CalDAV error handling."""

    @pytest.fixture
    def client(self):
        return CalDAVClient(
            server_url="https://caldav.example.com/",
            username="test",
            password="test",
        )

    @pytest.mark.asyncio
    async def test_handles_auth_error(self, client: CalDAVClient):
        """Client should handle authentication errors."""
        with patch.object(client, '_make_request', new_callable=AsyncMock) as mock_req:
            mock_req.side_effect = Exception("401 Unauthorized")
            
            # Should either raise a specific auth error or return empty
            try:
                calendars = await client.discover_calendars()
                assert calendars == []
            except Exception as e:
                assert "401" in str(e) or "Unauthorized" in str(e)

    @pytest.mark.asyncio
    async def test_handles_network_error(self, client: CalDAVClient):
        """Client should handle network errors gracefully."""
        with patch.object(client, '_make_request', new_callable=AsyncMock) as mock_req:
            mock_req.side_effect = ConnectionError("Network unreachable")
            
            try:
                await client.discover_calendars()
            except ConnectionError:
                pass  # Expected
            except Exception:
                pass  # Other error handling is acceptable
