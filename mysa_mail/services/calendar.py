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

from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Any, cast

import httpx

from mysa_mail.services.auth import AuthService, get_auth_service
from mysa_mail.services.calendar_models import CalendarEvent, CalendarInfo, ResponseStatus
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

GRAPH_API_BASE = "https://graph.microsoft.com/v1.0"


class CalendarService:
    """
    Microsoft Graph Calendar Service.

    Provides calendar operations for email context.
    """

    def __init__(
        self,
        auth_service: AuthService | None = None,
        access_token: str | None = None,
    ):
        """Initialize calendar service."""
        self.auth: AuthService | None = None if access_token else auth_service or get_auth_service()
        self._direct_token = access_token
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
        return cls(access_token=token)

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
        if self._direct_token:
            token = self._direct_token
        elif self.auth is not None:
            token = await self.auth.get_access_token()
        else:
            raise RuntimeError("CalendarService has neither auth service nor direct token")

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

            return cast(dict[str, Any], response.json())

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

    async def list_calendars(self) -> list[CalendarInfo]:
        """List calendars for the authenticated user."""
        result = await self._request(
            "GET",
            "/me/calendars",
            params={"$select": "id,name,color,hexColor,isDefaultCalendar,owner,canEdit"},
        )
        return [CalendarInfo.from_graph(item) for item in result.get("value", [])]

    async def get_events(
        self,
        start_date: datetime,
        end_date: datetime,
        calendar_id: str | None = None,
        max_results: int = 100,
    ) -> list[CalendarEvent]:
        """Get events in a date range, optionally from a specific calendar."""
        calendar_path = (
            f"/me/calendars/{calendar_id}/calendarView"
            if calendar_id
            else "/me/calendar/calendarView"
        )
        result = await self._request(
            "GET",
            calendar_path,
            params={
                "startDateTime": start_date.isoformat(),
                "endDateTime": end_date.isoformat(),
                "$top": max_results,
                "$orderby": "start/dateTime",
            },
        )
        return [CalendarEvent.from_graph(item) for item in result.get("value", [])]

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

        return await self.get_events(start_of_day, end_of_day)

    async def get_event(
        self,
        event_id: str,
        calendar_id: str | None = None,
    ) -> CalendarEvent:
        """
        Get a specific calendar event.

        Args:
            event_id: The event ID

        Returns:
            CalendarEvent object
        """
        result = await self._request("GET", self._event_endpoint(event_id, calendar_id))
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

    def _build_event_payload(
        self,
        *,
        subject: str | None,
        start: datetime | None,
        end: datetime | None,
        body: str | dict[str, Any] | None,
        time_zone: str,
        location: str | None,
        attendees: list[str | dict[str, Any]] | None,
        is_all_day: bool | None,
        recurrence: dict[str, Any] | None,
        is_online: bool,
        skip_missing: bool = False,
    ) -> dict[str, Any]:
        """Build a Microsoft Graph event payload without duplicating field glue."""
        event_data: dict[str, Any] = {}
        if subject is not None:
            event_data["subject"] = subject
        if start is not None:
            event_data["start"] = {"dateTime": start.isoformat(), "timeZone": time_zone}
        elif not skip_missing:
            raise ValueError("start is required")
        if end is not None:
            event_data["end"] = {"dateTime": end.isoformat(), "timeZone": time_zone}
        elif not skip_missing:
            raise ValueError("end is required")
        if body:
            event_data["body"] = body if isinstance(body, dict) else {
                "contentType": "text",
                "content": body,
            }
        if location is not None:
            event_data["location"] = {"displayName": location}
        if attendees is not None:
            event_data["attendees"] = [self._format_attendee(attendee) for attendee in attendees]
        if is_all_day is not None:
            event_data["isAllDay"] = is_all_day
        if recurrence is not None:
            event_data["recurrence"] = recurrence
        if is_online:
            event_data["isOnlineMeeting"] = True
            event_data["onlineMeetingProvider"] = "teamsForBusiness"
        return event_data

    @staticmethod
    def _event_endpoint(event_id: str, calendar_id: str | None = None) -> str:
        """Build a Graph event endpoint for default or explicit calendars."""
        if calendar_id:
            return f"/me/calendars/{calendar_id}/events/{event_id}"
        return f"/me/events/{event_id}"

    @staticmethod
    def _format_attendee(attendee: str | dict[str, Any]) -> dict[str, Any]:
        """Normalize route-friendly attendees into Graph's attendee shape."""
        if isinstance(attendee, str):
            return {"emailAddress": {"address": attendee}, "type": "required"}
        email = attendee.get("email") or attendee.get("address")
        name = attendee.get("name")
        email_address = {"address": email}
        if name:
            email_address["name"] = name
        return {"emailAddress": email_address, "type": attendee.get("type", "required")}

    async def create_event(
        self,
        subject: str,
        start: datetime,
        end: datetime,
        *,
        calendar_id: str | None = None,
        body: str | dict[str, Any] | None = None,
        time_zone: str = "UTC",
        location: str | None = None,
        attendees: list[str | dict[str, Any]] | None = None,
        is_all_day: bool = False,
        recurrence: dict[str, Any] | None = None,
        is_online: bool = False,
        is_online_meeting: bool | None = None,
    ) -> CalendarEvent:
        """Create a new calendar event."""
        event_data = self._build_event_payload(
            subject=subject,
            start=start,
            end=end,
            body=body,
            time_zone=time_zone,
            location=location,
            attendees=attendees,
            is_all_day=is_all_day,
            recurrence=recurrence,
            is_online=is_online_meeting if is_online_meeting is not None else is_online,
        )
        endpoint = f"/me/calendars/{calendar_id}/events" if calendar_id else "/me/events"
        result = await self._request("POST", endpoint, json_data=event_data)
        event = CalendarEvent.from_graph(result)
        logger.info("Created calendar event", event_id=event.id, subject=subject)
        return event

    async def update_event(
        self,
        event_id: str,
        *,
        calendar_id: str | None = None,
        subject: str | None = None,
        body: str | dict[str, Any] | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
        time_zone: str | None = None,
        location: str | None = None,
        attendees: list[str | dict[str, Any]] | None = None,
        is_all_day: bool | None = None,
    ) -> CalendarEvent:
        """Update an existing calendar event."""
        event_data = self._build_event_payload(
            subject=subject,
            start=start,
            end=end,
            body=body,
            time_zone=time_zone or "UTC",
            location=location,
            attendees=attendees,
            is_all_day=is_all_day,
            recurrence=None,
            is_online=False,
            skip_missing=True,
        )
        result = await self._request(
            "PATCH",
            self._event_endpoint(event_id, calendar_id),
            json_data=event_data,
        )
        return CalendarEvent.from_graph(result)

    async def delete_event(self, event_id: str, calendar_id: str | None = None) -> bool:
        """Delete a calendar event."""
        await self._request("DELETE", self._event_endpoint(event_id, calendar_id))
        return True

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


@lru_cache(maxsize=1)
def get_calendar_service() -> CalendarService:
    """Get the global calendar service instance."""
    return CalendarService()
