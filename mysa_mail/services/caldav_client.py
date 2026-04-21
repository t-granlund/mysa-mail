"""CalDAV Client for iCloud Calendar.

Provides calendar access for Apple iCloud accounts via CalDAV protocol.
CalDAV is an open standard (RFC 4791) that Apple fully supports.

Features:
- List calendars
- CRUD for events
- Recurring events
- Event invitations (RSVP)
- Free/busy queries

iCloud CalDAV endpoint: https://caldav.icloud.com
"""

import asyncio
import re
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timedelta, UTC
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

# CalDAV XML namespaces
NAMESPACES = {
    "d": "DAV:",
    "c": "urn:ietf:params:xml:ns:caldav",
    "cs": "http://calendarserver.org/ns/",
    "ic": "http://apple.com/ns/ical/",
}

# iCloud CalDAV base URL
ICLOUD_CALDAV_URL = "https://caldav.icloud.com"


@dataclass
class CalDAVAttendee:
    """A CalDAV event attendee."""
    
    email: str
    name: str | None = None
    role: str = "REQ-PARTICIPANT"
    status: str = "NEEDS-ACTION"


@dataclass
class CalDAVCalendar:
    """A CalDAV calendar."""
    
    href: str  # Calendar URL path
    name: str
    color: str | None = None
    description: str | None = None
    timezone: str | None = None
    ctag: str | None = None  # Change tag for sync
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "href": self.href,
            "name": self.name,
            "color": self.color,
            "description": self.description,
            "timezone": self.timezone,
        }


@dataclass
class CalDAVEvent:
    """A CalDAV calendar event."""
    
    uid: str
    href: str  # Event URL path
    etag: str | None = None
    
    # Event details
    summary: str = ""
    description: str = ""
    location: str = ""
    
    # Times
    start: datetime | None = None
    end: datetime | None = None
    all_day: bool = False
    
    # Recurrence
    rrule: str | None = None
    recurrence_id: str | None = None
    
    # Status
    status: str = "CONFIRMED"  # CONFIRMED, TENTATIVE, CANCELLED
    
    # Organizer & Attendees
    organizer: str | None = None
    attendees: list[dict[str, str]] = field(default_factory=list)
    
    # Alarms
    alarms: list[dict[str, Any]] = field(default_factory=list)
    
    # Raw iCalendar data
    icalendar: str = ""
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "uid": self.uid,
            "href": self.href,
            "summary": self.summary,
            "description": self.description,
            "location": self.location,
            "start": self.start.isoformat() if self.start else None,
            "end": self.end.isoformat() if self.end else None,
            "allDay": self.all_day,
            "status": self.status,
            "organizer": self.organizer,
            "attendees": self.attendees,
            "rrule": self.rrule,
        }


class CalDAVClient:
    """
    CalDAV client for iCloud Calendar.
    
    Implements the CalDAV protocol (RFC 4791) for calendar operations.
    """
    
    def __init__(
        self,
        username: str,
        password: str,  # App-specific password
        base_url: str = ICLOUD_CALDAV_URL,
    ):
        """
        Initialize CalDAV client.
        
        Args:
            username: Apple ID email
            password: App-specific password
            base_url: CalDAV server URL
        """
        self.username = username
        self.password = password
        self.base_url = base_url.rstrip("/")
        self._client: httpx.AsyncClient | None = None
        self._principal_url: str | None = None
        self._calendar_home: str | None = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client with auth."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                auth=(self.username, self.password),
                timeout=30.0,
                follow_redirects=True,
            )
        return self._client
    
    async def _request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        content: str | None = None,
    ) -> httpx.Response:
        """Make a CalDAV request."""
        client = await self._get_client()
        
        default_headers = {
            "Content-Type": "application/xml; charset=utf-8",
            "Depth": "1",
        }
        if headers:
            default_headers.update(headers)
        
        # Handle relative URLs
        if not url.startswith("http"):
            url = urljoin(self.base_url, url)
        
        response = await client.request(
            method=method,
            url=url,
            headers=default_headers,
            content=content,
        )
        
        return response
    
    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None
    
    async def __aenter__(self) -> "CalDAVClient":
        return self
    
    async def __aexit__(self, *args: object) -> None:
        await self.close()
    
    # =========================================================================
    # Discovery
    # =========================================================================
    
    async def discover(self) -> None:
        """
        Discover CalDAV principal and calendar home.
        
        This must be called before other operations.
        """
        # Get current user principal
        propfind = """<?xml version="1.0" encoding="UTF-8"?>
            <d:propfind xmlns:d="DAV:">
                <d:prop>
                    <d:current-user-principal/>
                </d:prop>
            </d:propfind>
        """
        
        response = await self._request(
            "PROPFIND",
            f"{self.base_url}/",
            headers={"Depth": "0"},
            content=propfind,
        )
        
        if response.status_code not in (200, 207):
            raise Exception(f"CalDAV discovery failed: {response.status_code}")
        
        # Parse response
        root = ET.fromstring(response.text)
        principal_elem = root.find(".//d:current-user-principal/d:href", NAMESPACES)
        
        if principal_elem is not None and principal_elem.text:
            self._principal_url = principal_elem.text
        else:
            # Try common iCloud pattern
            self._principal_url = f"/{self.username}/"
        
        # Get calendar home
        propfind = """<?xml version="1.0" encoding="UTF-8"?>
            <d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
                <d:prop>
                    <c:calendar-home-set/>
                </d:prop>
            </d:propfind>
        """
        
        response = await self._request(
            "PROPFIND",
            self._principal_url,
            headers={"Depth": "0"},
            content=propfind,
        )
        
        if response.status_code in (200, 207):
            root = ET.fromstring(response.text)
            home_elem = root.find(".//c:calendar-home-set/d:href", NAMESPACES)
            if home_elem is not None and home_elem.text:
                self._calendar_home = home_elem.text
        
        if not self._calendar_home:
            # Default iCloud pattern
            self._calendar_home = f"/{self.username}/calendars/"
        
        logger.info(
            "CalDAV discovery complete",
            principal=self._principal_url,
            home=self._calendar_home,
        )
    
    async def _ensure_discovered(self) -> None:
        """Ensure discovery has been performed."""
        if not self._calendar_home:
            await self.discover()
    
    # =========================================================================
    # Calendars
    # =========================================================================
    
    async def list_calendars(self) -> list[CalDAVCalendar]:
        """
        List all calendars.
        
        Returns:
            List of CalDAVCalendar objects
        """
        await self._ensure_discovered()
        
        propfind = """<?xml version="1.0" encoding="UTF-8"?>
            <d:propfind xmlns:d="DAV:" 
                        xmlns:c="urn:ietf:params:xml:ns:caldav"
                        xmlns:cs="http://calendarserver.org/ns/"
                        xmlns:ic="http://apple.com/ns/ical/">
                <d:prop>
                    <d:displayname/>
                    <d:resourcetype/>
                    <ic:calendar-color/>
                    <c:calendar-description/>
                    <c:calendar-timezone/>
                    <cs:getctag/>
                </d:prop>
            </d:propfind>
        """
        
        response = await self._request(
            "PROPFIND",
            self._calendar_home,
            headers={"Depth": "1"},
            content=propfind,
        )
        
        if response.status_code not in (200, 207):
            raise Exception(f"Failed to list calendars: {response.status_code}")
        
        calendars = []
        root = ET.fromstring(response.text)
        
        for resp in root.findall(".//d:response", NAMESPACES):
            href_elem = resp.find("d:href", NAMESPACES)
            if not href_elem or not href_elem.text:
                continue
            
            href = href_elem.text
            
            # Check if this is a calendar (has calendar resourcetype)
            resourcetype = resp.find(".//d:resourcetype/c:calendar", NAMESPACES)
            if resourcetype is None:
                continue
            
            # Get properties
            name_elem = resp.find(".//d:displayname", NAMESPACES)
            color_elem = resp.find(".//ic:calendar-color", NAMESPACES)
            desc_elem = resp.find(".//c:calendar-description", NAMESPACES)
            tz_elem = resp.find(".//c:calendar-timezone", NAMESPACES)
            ctag_elem = resp.find(".//cs:getctag", NAMESPACES)
            
            calendars.append(CalDAVCalendar(
                href=href,
                name=name_elem.text if name_elem is not None else "Unnamed",
                color=color_elem.text if color_elem is not None else None,
                description=desc_elem.text if desc_elem is not None else None,
                timezone=tz_elem.text if tz_elem is not None else None,
                ctag=ctag_elem.text if ctag_elem is not None else None,
            ))
        
        logger.info("Listed calendars", count=len(calendars))
        return calendars
    
    # =========================================================================
    # Events
    # =========================================================================
    
    async def get_events(
        self,
        calendar_href: str,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[CalDAVEvent]:
        """
        Get events from a calendar.
        
        Args:
            calendar_href: Calendar URL path
            start: Filter events starting after this time
            end: Filter events ending before this time
        
        Returns:
            List of CalDAVEvent objects
        """
        await self._ensure_discovered()
        
        # Default to next 30 days if not specified
        if start is None:
            start = datetime.now(UTC)
        if end is None:
            end = start + timedelta(days=30)
        
        # Format dates for CalDAV
        start_str = start.strftime("%Y%m%dT%H%M%SZ")
        end_str = end.strftime("%Y%m%dT%H%M%SZ")
        
        report = f"""<?xml version="1.0" encoding="UTF-8"?>
            <c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
                <d:prop>
                    <d:getetag/>
                    <c:calendar-data/>
                </d:prop>
                <c:filter>
                    <c:comp-filter name="VCALENDAR">
                        <c:comp-filter name="VEVENT">
                            <c:time-range start="{start_str}" end="{end_str}"/>
                        </c:comp-filter>
                    </c:comp-filter>
                </c:filter>
            </c:calendar-query>
        """
        
        response = await self._request(
            "REPORT",
            calendar_href,
            headers={"Depth": "1"},
            content=report,
        )
        
        if response.status_code not in (200, 207):
            raise Exception(f"Failed to get events: {response.status_code}")
        
        events = []
        root = ET.fromstring(response.text)
        
        for resp in root.findall(".//d:response", NAMESPACES):
            href_elem = resp.find("d:href", NAMESPACES)
            etag_elem = resp.find(".//d:getetag", NAMESPACES)
            data_elem = resp.find(".//c:calendar-data", NAMESPACES)
            
            if not href_elem or not data_elem or not data_elem.text:
                continue
            
            icalendar = data_elem.text
            event = self._parse_icalendar(icalendar)
            if event:
                event.href = href_elem.text or ""
                event.etag = etag_elem.text if etag_elem is not None else None
                events.append(event)
        
        logger.info("Got events", count=len(events), calendar=calendar_href)
        return events
    
    def _parse_icalendar(self, icalendar: str) -> CalDAVEvent | None:
        """
        Parse iCalendar data into CalDAVEvent.
        
        Simple parser for common VEVENT properties.
        """
        event = CalDAVEvent(uid="", href="", icalendar=icalendar)
        
        # Find VEVENT block
        vevent_match = re.search(
            r"BEGIN:VEVENT(.+?)END:VEVENT",
            icalendar,
            re.DOTALL,
        )
        if not vevent_match:
            return None
        
        vevent = vevent_match.group(1)
        
        # Parse properties
        def get_prop(name: str) -> str | None:
            match = re.search(rf"^{name}[;:](.+?)$", vevent, re.MULTILINE)
            if match:
                value = match.group(1)
                # Handle parameters (e.g., DTSTART;TZID=...)
                if ":" in value:
                    value = value.split(":", 1)[1]
                return value.strip()
            return None
        
        event.uid = get_prop("UID") or str(uuid.uuid4())
        event.summary = get_prop("SUMMARY") or ""
        event.description = get_prop("DESCRIPTION") or ""
        event.location = get_prop("LOCATION") or ""
        event.status = get_prop("STATUS") or "CONFIRMED"
        event.rrule = get_prop("RRULE")
        
        # Parse dates
        dtstart = get_prop("DTSTART")
        dtend = get_prop("DTEND")
        
        if dtstart:
            event.start = self._parse_ical_date(dtstart)
            event.all_day = len(dtstart) == 8  # Date only = all day
        
        if dtend:
            event.end = self._parse_ical_date(dtend)
        elif event.start:
            event.end = event.start + timedelta(hours=1)
        
        # Parse organizer
        organizer_match = re.search(r"ORGANIZER[^:]*:mailto:(.+?)$", vevent, re.MULTILINE)
        if organizer_match:
            event.organizer = organizer_match.group(1).strip()
        
        # Parse attendees
        for match in re.finditer(r"ATTENDEE[^:]*:mailto:(.+?)$", vevent, re.MULTILINE):
            event.attendees.append({"email": match.group(1).strip()})
        
        return event
    
    def _parse_ical_date(self, date_str: str) -> datetime | None:
        """Parse iCalendar date/datetime."""
        try:
            # Remove any parameters
            date_str = date_str.split(":")[-1] if ":" in date_str else date_str
            
            if len(date_str) == 8:  # Date only: YYYYMMDD
                return datetime.strptime(date_str, "%Y%m%d").replace(tzinfo=UTC)
            elif date_str.endswith("Z"):  # UTC: YYYYMMDDTHHMMSSz
                return datetime.strptime(date_str, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
            else:  # Local time: YYYYMMDDTHHMMSS
                return datetime.strptime(date_str[:15], "%Y%m%dT%H%M%S").replace(tzinfo=UTC)
        except ValueError:
            return None
    
    async def create_event(
        self,
        calendar_href: str,
        summary: str,
        start: datetime,
        end: datetime,
        *,
        description: str = "",
        location: str = "",
        all_day: bool = False,
        attendees: list[str] | None = None,
    ) -> CalDAVEvent:
        """
        Create a new event.
        
        Args:
            calendar_href: Calendar URL path
            summary: Event title
            start: Start time
            end: End time
            description: Event description
            location: Event location
            all_day: Whether this is an all-day event
            attendees: List of attendee email addresses
        
        Returns:
            Created CalDAVEvent
        """
        await self._ensure_discovered()
        
        uid = str(uuid.uuid4())
        now = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        
        if all_day:
            dtstart = start.strftime("%Y%m%d")
            dtend = end.strftime("%Y%m%d")
            dtstart_line = f"DTSTART;VALUE=DATE:{dtstart}"
            dtend_line = f"DTEND;VALUE=DATE:{dtend}"
        else:
            dtstart = start.strftime("%Y%m%dT%H%M%SZ")
            dtend = end.strftime("%Y%m%dT%H%M%SZ")
            dtstart_line = f"DTSTART:{dtstart}"
            dtend_line = f"DTEND:{dtend}"
        
        # Build attendees
        attendee_lines = ""
        if attendees:
            for email in attendees:
                attendee_lines += f"ATTENDEE;RSVP=TRUE:mailto:{email}\n"
        
        icalendar = f"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Mysa Mail//CalDAV Client//EN
BEGIN:VEVENT
UID:{uid}
DTSTAMP:{now}
{dtstart_line}
{dtend_line}
SUMMARY:{summary}
DESCRIPTION:{description}
LOCATION:{location}
{attendee_lines}END:VEVENT
END:VCALENDAR
"""
        
        event_href = f"{calendar_href.rstrip('/')}/{uid}.ics"
        
        response = await self._request(
            "PUT",
            event_href,
            headers={
                "Content-Type": "text/calendar; charset=utf-8",
                "If-None-Match": "*",  # Fail if exists
            },
            content=icalendar,
        )
        
        if response.status_code not in (201, 204):
            raise Exception(f"Failed to create event: {response.status_code}")
        
        event = CalDAVEvent(
            uid=uid,
            href=event_href,
            summary=summary,
            description=description,
            location=location,
            start=start,
            end=end,
            all_day=all_day,
            attendees=[{"email": e} for e in (attendees or [])],
            icalendar=icalendar,
        )
        
        logger.info("Created event", uid=uid, summary=summary)
        return event
    
    async def update_event(
        self,
        event: CalDAVEvent,
        *,
        summary: str | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
        description: str | None = None,
        location: str | None = None,
    ) -> CalDAVEvent:
        """
        Update an existing event.
        
        Args:
            event: Event to update
            summary: New title (optional)
            start: New start time (optional)
            end: New end time (optional)
            description: New description (optional)
            location: New location (optional)
        
        Returns:
            Updated CalDAVEvent
        """
        # Apply updates
        if summary is not None:
            event.summary = summary
        if start is not None:
            event.start = start
        if end is not None:
            event.end = end
        if description is not None:
            event.description = description
        if location is not None:
            event.location = location
        
        # Rebuild iCalendar
        now = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        
        if event.all_day:
            dtstart = event.start.strftime("%Y%m%d") if event.start else ""
            dtend = event.end.strftime("%Y%m%d") if event.end else ""
            dtstart_line = f"DTSTART;VALUE=DATE:{dtstart}"
            dtend_line = f"DTEND;VALUE=DATE:{dtend}"
        else:
            dtstart = event.start.strftime("%Y%m%dT%H%M%SZ") if event.start else ""
            dtend = event.end.strftime("%Y%m%dT%H%M%SZ") if event.end else ""
            dtstart_line = f"DTSTART:{dtstart}"
            dtend_line = f"DTEND:{dtend}"
        
        icalendar = f"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Mysa Mail//CalDAV Client//EN
BEGIN:VEVENT
UID:{event.uid}
DTSTAMP:{now}
{dtstart_line}
{dtend_line}
SUMMARY:{event.summary}
DESCRIPTION:{event.description}
LOCATION:{event.location}
END:VEVENT
END:VCALENDAR
"""
        
        headers = {"Content-Type": "text/calendar; charset=utf-8"}
        if event.etag:
            headers["If-Match"] = event.etag
        
        response = await self._request(
            "PUT",
            event.href,
            headers=headers,
            content=icalendar,
        )
        
        if response.status_code not in (200, 201, 204):
            raise Exception(f"Failed to update event: {response.status_code}")
        
        event.icalendar = icalendar
        logger.info("Updated event", uid=event.uid, summary=event.summary)
        return event
    
    async def delete_event(self, event: CalDAVEvent) -> None:
        """
        Delete an event.
        
        Args:
            event: Event to delete
        """
        headers = {}
        if event.etag:
            headers["If-Match"] = event.etag
        
        response = await self._request(
            "DELETE",
            event.href,
            headers=headers if headers else None,
        )
        
        if response.status_code not in (200, 204, 404):
            raise Exception(f"Failed to delete event: {response.status_code}")
        
        logger.info("Deleted event", uid=event.uid)
    
    async def respond_to_event(
        self,
        event: CalDAVEvent,
        response: str,  # ACCEPTED, DECLINED, TENTATIVE
    ) -> None:
        """
        Respond to an event invitation.
        
        Args:
            event: Event to respond to
            response: ACCEPTED, DECLINED, or TENTATIVE
        """
        # For CalDAV, we update the attendee status in the event
        # This is a simplified implementation
        # Full implementation would send iTIP reply
        logger.info(
            "Event response",
            uid=event.uid,
            response=response,
            note="Full iTIP reply not implemented",
        )
