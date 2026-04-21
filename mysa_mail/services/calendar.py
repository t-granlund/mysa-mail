"""Microsoft Graph Calendar Service.

Provides calendar integration for email context:
- Fetch related calendar events for emails
- Detect meeting requests/responses
- Create events from emails
- Check availability

Requires additional Graph permissions:
- Calendars.Read
- Calendars.ReadWrite (for creating events)
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, UTC
from enum import StrEnum
from typing import Any

import httpx

from mysa_mail.services.auth import AuthService, get_auth_service
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

GRAPH_API_BASE = "https://graph.microsoft.com/v1.0"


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


@dataclass
class CalendarEvent:
    """A calendar event."""
    
    id: str
    subject: str
    start: datetime
    end: datetime
    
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
    web_link: str | None = None
    
    # Recurrence
    event_type: EventType = EventType.SINGLE
    series_master_id: str | None = None
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "subject": self.subject,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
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
            "webLink": self.web_link,
        }
    
    @classmethod
    def from_graph(cls, data: dict[str, Any]) -> "CalendarEvent":
        """Create from Graph API response."""
        # Parse start/end times
        start_data = data.get("start", {})
        end_data = data.get("end", {})
        
        start = datetime.fromisoformat(
            start_data.get("dateTime", "").replace("Z", "+00:00")
        ) if start_data.get("dateTime") else datetime.now(UTC)
        
        end = datetime.fromisoformat(
            end_data.get("dateTime", "").replace("Z", "+00:00")
        ) if end_data.get("dateTime") else start + timedelta(hours=1)
        
        # Parse organizer
        organizer = data.get("organizer", {}).get("emailAddress", {})
        
        # Parse attendees
        attendees = [
            {
                "email": a.get("emailAddress", {}).get("address"),
                "name": a.get("emailAddress", {}).get("name"),
                "status": a.get("status", {}).get("response"),
                "type": a.get("type"),
            }
            for a in data.get("attendees", [])
        ]
        
        # Parse response status
        response_data = data.get("responseStatus", {})
        try:
            response_status = ResponseStatus(response_data.get("response", "none"))
        except ValueError:
            response_status = ResponseStatus.NONE
        
        # Parse event type
        try:
            event_type = EventType(data.get("type", "singleInstance"))
        except ValueError:
            event_type = EventType.SINGLE
        
        # Parse location
        location_data = data.get("location", {})
        location = location_data.get("displayName")
        
        # Online meeting
        online_meeting = data.get("onlineMeeting", {}) or {}
        is_online = data.get("isOnlineMeeting", False)
        online_url = online_meeting.get("joinUrl")
        
        return cls(
            id=data.get("id", ""),
            subject=data.get("subject", "No subject"),
            start=start,
            end=end,
            location=location,
            is_online=is_online,
            online_meeting_url=online_url,
            organizer_email=organizer.get("address"),
            organizer_name=organizer.get("name"),
            attendees=attendees,
            is_all_day=data.get("isAllDay", False),
            is_cancelled=data.get("isCancelled", False),
            response_status=response_status,
            body_preview=data.get("bodyPreview", ""),
            web_link=data.get("webLink"),
            event_type=event_type,
            series_master_id=data.get("seriesMasterId"),
        )


class CalendarService:
    """
    Microsoft Graph Calendar Service.
    
    Provides calendar operations for email context.
    """
    
    def __init__(self, auth_service: AuthService | None = None):
        """
        Initialize calendar service.
        
        Args:
            auth_service: Authentication service (uses default if None)
        """
        self.auth = auth_service or get_auth_service()
        self._client: httpx.AsyncClient | None = None
    
    @classmethod
    def from_access_token(cls, token: str) -> "CalendarService":
        """
        Create service with pre-obtained access token.
        
        Args:
            token: Microsoft Graph access token
        
        Returns:
            CalendarService configured to use the provided token
        """
        instance = cls.__new__(cls)
        instance.auth = None
        instance._direct_token = token
        instance._client = None
        return instance
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=GRAPH_API_BASE,
                timeout=30.0,
            )
        return self._client
    
    async def _get_headers(self) -> dict[str, str]:
        """Get request headers with auth token."""
        if hasattr(self, "_direct_token") and self._direct_token:
            token = self._direct_token
        else:
            token = await self.auth.get_access_token()
        
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
        json_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make authenticated Graph API request."""
        client = await self._get_client()
        headers = await self._get_headers()
        
        try:
            response = await client.request(
                method=method,
                url=endpoint,
                headers=headers,
                params=params,
                json=json_data,
            )
            response.raise_for_status()
            
            if response.status_code == 204:
                return {}
            
            return response.json()
            
        except httpx.HTTPStatusError as e:
            logger.error(
                "Calendar API error",
                endpoint=endpoint,
                status_code=e.response.status_code,
                error=e.response.text,
            )
            raise
    
    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    async def __aenter__(self) -> "CalendarService":
        return self
    
    async def __aexit__(self, *args: object) -> None:
        await self.close()
    
    # =========================================================================
    # Calendar Operations
    # =========================================================================
    
    async def get_upcoming_events(
        self,
        days: int = 7,
        max_results: int = 50,
    ) -> list[CalendarEvent]:
        """
        Get upcoming calendar events.
        
        Args:
            days: Number of days to look ahead
            max_results: Maximum events to return
        
        Returns:
            List of CalendarEvent objects
        """
        now = datetime.now(UTC)
        end_date = now + timedelta(days=days)
        
        result = await self._request(
            "GET",
            "/me/calendar/calendarView",
            params={
                "startDateTime": now.isoformat(),
                "endDateTime": end_date.isoformat(),
                "$top": max_results,
                "$orderby": "start/dateTime",
                "$select": "id,subject,start,end,location,isOnlineMeeting,"
                          "onlineMeeting,organizer,attendees,isAllDay,"
                          "isCancelled,responseStatus,bodyPreview,webLink,type",
            },
        )
        
        events = [CalendarEvent.from_graph(e) for e in result.get("value", [])]
        logger.debug("Fetched upcoming events", count=len(events), days=days)
        return events
    
    async def get_events_for_date(
        self,
        date: datetime,
    ) -> list[CalendarEvent]:
        """
        Get events for a specific date.
        
        Args:
            date: The date to get events for
        
        Returns:
            List of events on that date
        """
        start_of_day = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)
        
        result = await self._request(
            "GET",
            "/me/calendar/calendarView",
            params={
                "startDateTime": start_of_day.isoformat(),
                "endDateTime": end_of_day.isoformat(),
                "$orderby": "start/dateTime",
            },
        )
        
        return [CalendarEvent.from_graph(e) for e in result.get("value", [])]
    
    async def get_event(self, event_id: str) -> CalendarEvent:
        """
        Get a specific calendar event.
        
        Args:
            event_id: The event ID
        
        Returns:
            CalendarEvent object
        """
        result = await self._request("GET", f"/me/events/{event_id}")
        return CalendarEvent.from_graph(result)
    
    async def find_related_events(
        self,
        email_subject: str,
        sender_email: str,
        date_range_days: int = 14,
    ) -> list[CalendarEvent]:
        """
        Find calendar events related to an email.
        
        Searches for events that might be related based on:
        - Subject similarity
        - Sender as organizer or attendee
        - Time proximity
        
        Args:
            email_subject: Subject of the email
            sender_email: Sender's email address
            date_range_days: Days to search (past and future)
        
        Returns:
            List of potentially related events
        """
        now = datetime.now(UTC)
        start_date = now - timedelta(days=date_range_days)
        end_date = now + timedelta(days=date_range_days)
        
        result = await self._request(
            "GET",
            "/me/calendar/calendarView",
            params={
                "startDateTime": start_date.isoformat(),
                "endDateTime": end_date.isoformat(),
                "$top": 100,
            },
        )
        
        events = [CalendarEvent.from_graph(e) for e in result.get("value", [])]
        
        # Filter for relevance
        related = []
        subject_lower = email_subject.lower() if email_subject else ""
        sender_lower = sender_email.lower() if sender_email else ""
        
        for event in events:
            # Check subject similarity
            event_subject_lower = event.subject.lower()
            subject_match = any(
                word in event_subject_lower 
                for word in subject_lower.split() 
                if len(word) > 3
            )
            
            # Check if sender is organizer or attendee
            organizer_match = (
                event.organizer_email and 
                event.organizer_email.lower() == sender_lower
            )
            attendee_match = any(
                a.get("email", "").lower() == sender_lower 
                for a in event.attendees
            )
            
            if subject_match or organizer_match or attendee_match:
                related.append(event)
        
        logger.debug(
            "Found related events",
            email_subject=email_subject[:50] if email_subject else None,
            related_count=len(related),
        )
        
        return related
    
    async def create_event(
        self,
        subject: str,
        start: datetime,
        end: datetime,
        *,
        body: str | None = None,
        location: str | None = None,
        attendees: list[str] | None = None,
        is_online: bool = False,
    ) -> CalendarEvent:
        """
        Create a new calendar event.
        
        Args:
            subject: Event subject
            start: Start time
            end: End time
            body: Event body/description
            location: Location string
            attendees: List of attendee email addresses
            is_online: Whether to create as online meeting
        
        Returns:
            Created CalendarEvent
        """
        event_data: dict[str, Any] = {
            "subject": subject,
            "start": {
                "dateTime": start.isoformat(),
                "timeZone": "UTC",
            },
            "end": {
                "dateTime": end.isoformat(),
                "timeZone": "UTC",
            },
        }
        
        if body:
            event_data["body"] = {
                "contentType": "text",
                "content": body,
            }
        
        if location:
            event_data["location"] = {"displayName": location}
        
        if attendees:
            event_data["attendees"] = [
                {
                    "emailAddress": {"address": email},
                    "type": "required",
                }
                for email in attendees
            ]
        
        if is_online:
            event_data["isOnlineMeeting"] = True
            event_data["onlineMeetingProvider"] = "teamsForBusiness"
        
        result = await self._request(
            "POST",
            "/me/events",
            json_data=event_data,
        )
        
        event = CalendarEvent.from_graph(result)
        logger.info("Created calendar event", event_id=event.id, subject=subject)
        return event
    
    async def respond_to_event(
        self,
        event_id: str,
        response: ResponseStatus,
        send_response: bool = True,
        comment: str | None = None,
    ) -> None:
        """
        Respond to a meeting invitation.
        
        Args:
            event_id: Event ID to respond to
            response: Accept, decline, or tentative
            send_response: Whether to send response to organizer
            comment: Optional comment to include
        """
        if response == ResponseStatus.ACCEPTED:
            endpoint = f"/me/events/{event_id}/accept"
        elif response == ResponseStatus.DECLINED:
            endpoint = f"/me/events/{event_id}/decline"
        elif response == ResponseStatus.TENTATIVE:
            endpoint = f"/me/events/{event_id}/tentativelyAccept"
        else:
            raise ValueError(f"Invalid response: {response}")
        
        body: dict[str, Any] = {"sendResponse": send_response}
        if comment:
            body["comment"] = comment
        
        await self._request("POST", endpoint, json_data=body)
        logger.info("Responded to event", event_id=event_id, response=response.value)
    
    async def get_free_busy(
        self,
        start: datetime,
        end: datetime,
        emails: list[str] | None = None,
    ) -> dict[str, list[dict[str, Any]]]:
        """
        Get free/busy information.
        
        Args:
            start: Start of time range
            end: End of time range
            emails: Email addresses to check (None for current user)
        
        Returns:
            Dict mapping email to list of busy periods
        """
        schedules = emails or ["me"]
        
        result = await self._request(
            "POST",
            "/me/calendar/getSchedule",
            json_data={
                "schedules": schedules,
                "startTime": {
                    "dateTime": start.isoformat(),
                    "timeZone": "UTC",
                },
                "endTime": {
                    "dateTime": end.isoformat(),
                    "timeZone": "UTC",
                },
                "availabilityViewInterval": 30,
            },
        )
        
        schedules_data = result.get("value", [])
        free_busy = {}
        
        for schedule in schedules_data:
            email = schedule.get("scheduleId", "unknown")
            items = schedule.get("scheduleItems", [])
            free_busy[email] = items
        
        return free_busy


# Global service instance
_calendar_service: CalendarService | None = None


def get_calendar_service() -> CalendarService:
    """Get the global calendar service instance."""
    global _calendar_service
    if _calendar_service is None:
        _calendar_service = CalendarService()
    return _calendar_service
