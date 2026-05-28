"""Calendar service data models.

These models are intentionally provider-shaped around Microsoft Graph today,
but kept separate from the HTTP service so mapping and route code can share a
single contract without circular nonsense. Nonsense is for npm audit reports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any


class EventType(StrEnum):
    """Calendar event types."""

    SINGLE = "singleInstance"
    OCCURRENCE = "occurrence"
    EXCEPTION = "exception"
    SERIES_MASTER = "seriesMaster"


class ResponseStatus(StrEnum):
    """Meeting response status."""

    NONE = "none"
    ORGANIZER = "organizer"
    TENTATIVE = "tentativelyAccepted"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    NOT_RESPONDED = "notResponded"


@dataclass(slots=True)
class CalendarInfo:
    """A Microsoft Graph calendar."""

    id: str
    name: str
    color: str | None = None
    is_default: bool = False
    owner: str | None = None
    can_edit: bool = True

    @classmethod
    def from_graph(cls, data: dict[str, Any]) -> CalendarInfo:
        """Create from Graph API response."""
        owner = data.get("owner", {}) or {}
        return cls(
            id=data.get("id", ""),
            name=data.get("name", "Unnamed calendar"),
            color=data.get("hexColor") or data.get("color"),
            is_default=data.get("isDefaultCalendar", False),
            owner=owner.get("address") or owner.get("name"),
            can_edit=data.get("canEdit", True),
        )


@dataclass(slots=True)
class CalendarEvent:
    """A calendar event."""

    id: str
    subject: str
    start: datetime
    end: datetime

    # Calendar metadata
    calendar_id: str | None = None
    time_zone: str = "UTC"

    # Location
    location: str | None = None
    is_online: bool = False
    online_meeting_url: str | None = None

    # Participants
    organizer_email: str | None = None
    organizer_name: str | None = None
    attendees: list[dict[str, Any]] = field(default_factory=list)

    # Status
    is_all_day: bool = False
    is_cancelled: bool = False
    response_status: ResponseStatus = ResponseStatus.NONE

    # Content
    body_preview: str = ""
    body_content: str | None = None
    web_link: str | None = None

    # Recurrence
    event_type: EventType = EventType.SINGLE
    series_master_id: str | None = None
    recurrence: dict[str, Any] | None = None

    @property
    def is_online_meeting(self) -> bool:
        """Route-friendly alias for Microsoft Graph's isOnlineMeeting."""
        return self.is_online

    @property
    def is_recurring(self) -> bool:
        """Whether the event is part of a recurring series."""
        return self.recurrence is not None or self.event_type != EventType.SINGLE

    @property
    def organizer(self) -> str | None:
        """Best display value for the organizer."""
        return self.organizer_name or self.organizer_email

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a JSON-friendly dict."""
        return {
            "id": self.id,
            "calendarId": self.calendar_id,
            "subject": self.subject,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "timeZone": self.time_zone,
            "location": self.location,
            "isOnline": self.is_online,
            "onlineMeetingUrl": self.online_meeting_url,
            "organizerEmail": self.organizer_email,
            "organizerName": self.organizer_name,
            "attendees": self.attendees,
            "isAllDay": self.is_all_day,
            "isCancelled": self.is_cancelled,
            "responseStatus": self.response_status.value,
            "bodyPreview": self.body_preview,
            "bodyContent": self.body_content,
            "webLink": self.web_link,
        }

    @classmethod
    def from_graph(cls, data: dict[str, Any]) -> CalendarEvent:
        """Create from Graph API response."""
        start_data = data.get("start", {}) or {}
        end_data = data.get("end", {}) or {}
        start = _parse_graph_datetime(start_data)
        end = _parse_graph_datetime(end_data, default=start + timedelta(hours=1))

        organizer = data.get("organizer", {}).get("emailAddress", {}) or {}
        attendees = [
            {
                "email": attendee.get("emailAddress", {}).get("address"),
                "name": attendee.get("emailAddress", {}).get("name"),
                "status": attendee.get("status", {}).get("response"),
                "type": attendee.get("type"),
            }
            for attendee in data.get("attendees", [])
        ]

        response_data = data.get("responseStatus", {}) or {}
        try:
            response_status = ResponseStatus(response_data.get("response", "none"))
        except ValueError:
            response_status = ResponseStatus.NONE

        try:
            event_type = EventType(data.get("type", "singleInstance"))
        except ValueError:
            event_type = EventType.SINGLE

        location_data = data.get("location", {}) or {}
        online_meeting = data.get("onlineMeeting", {}) or {}
        body_data = data.get("body", {}) or {}

        return cls(
            id=data.get("id", ""),
            calendar_id=data.get("calendarId"),
            subject=data.get("subject", "No subject"),
            start=start,
            end=end,
            time_zone=start_data.get("timeZone") or "UTC",
            location=location_data.get("displayName"),
            is_online=data.get("isOnlineMeeting", False),
            online_meeting_url=online_meeting.get("joinUrl"),
            organizer_email=organizer.get("address"),
            organizer_name=organizer.get("name"),
            attendees=attendees,
            is_all_day=data.get("isAllDay", False),
            is_cancelled=data.get("isCancelled", False),
            response_status=response_status,
            body_preview=data.get("bodyPreview", ""),
            body_content=body_data.get("content"),
            web_link=data.get("webLink"),
            event_type=event_type,
            series_master_id=data.get("seriesMasterId"),
            recurrence=data.get("recurrence"),
        )


def _parse_graph_datetime(value: dict[str, Any], *, default: datetime | None = None) -> datetime:
    """Parse a Graph datetime payload with a boring, explicit fallback."""
    date_time = value.get("dateTime")
    if not date_time:
        return default or datetime.now(UTC)
    return datetime.fromisoformat(date_time.replace("Z", "+00:00"))
