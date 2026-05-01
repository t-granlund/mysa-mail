"""Calendar API routes.

Provides calendar management for:
- Microsoft Graph Calendar
- iCloud CalDAV
"""

from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from mysa_mail.services.auth import AuthService
from mysa_mail.services.calendar import CalendarService
from mysa_mail.services.caldav_client import CalDAVClient
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/calendar", tags=["Calendar"])


# --- Models ---

class CalendarResponse(BaseModel):
    """Calendar information."""
    id: str
    name: str
    color: str | None = None
    is_default: bool = False
    owner: str | None = None
    can_edit: bool = True


class AttendeeRequest(BaseModel):
    """Event attendee."""
    email: str
    name: str | None = None
    type: str = "required"  # required, optional, resource


class EventTimeRequest(BaseModel):
    """Event time with timezone."""
    date_time: datetime = Field(alias="dateTime")
    time_zone: str = Field(default="UTC", alias="timeZone")


class CreateEventRequest(BaseModel):
    """Request to create a calendar event."""
    calendar_id: str | None = None
    subject: str
    body: dict | None = None  # {content: str, contentType: "text" | "html"}
    start: EventTimeRequest
    end: EventTimeRequest
    location: dict | None = None  # {displayName: str}
    attendees: list[AttendeeRequest] | None = None
    is_all_day: bool = False
    recurrence: dict | None = None
    is_online_meeting: bool = False


class UpdateEventRequest(BaseModel):
    """Request to update a calendar event."""
    subject: str | None = None
    body: dict | None = None
    start: EventTimeRequest | None = None
    end: EventTimeRequest | None = None
    location: dict | None = None
    attendees: list[AttendeeRequest] | None = None
    is_all_day: bool | None = None


class EventResponse(BaseModel):
    """Calendar event response."""
    id: str
    calendar_id: str | None = None
    subject: str
    body_preview: str | None = None
    body_content: str | None = None
    start: datetime
    end: datetime
    time_zone: str = "UTC"
    location: str | None = None
    is_all_day: bool = False
    is_recurring: bool = False
    organizer: str | None = None
    attendees: list[dict] | None = None
    response_status: str | None = None  # accepted, tentative, declined, none
    web_link: str | None = None
    is_online_meeting: bool = False
    online_meeting_url: str | None = None


class RespondToEventRequest(BaseModel):
    """Request to respond to a meeting invitation."""
    comment: str | None = None
    send_response: bool = True


# --- Dependency ---

async def get_calendar_service() -> CalendarService:
    """Get calendar service for the current user."""
    # Use the default auth service to get token
    auth = AuthService()
    token = await auth.get_access_token()
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return CalendarService(access_token=token)


# --- Routes ---

@router.get("/calendars", response_model=list[CalendarResponse])
async def list_calendars(
    account_id: str | None = Query(None, description="Filter by account"),
    service: CalendarService = Depends(get_calendar_service),
):
    """
    List all calendars for the authenticated user.
    
    Returns calendars from Microsoft 365 and/or iCloud depending on connected accounts.
    """
    try:
        calendars = await service.list_calendars()
        return [
            CalendarResponse(
                id=cal.id,
                name=cal.name,
                color=cal.color,
                is_default=cal.is_default,
                owner=cal.owner,
                can_edit=cal.can_edit,
            )
            for cal in calendars
        ]
    except Exception as e:
        logger.error("Failed to list calendars", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to list calendars")


@router.get("/events", response_model=list[EventResponse])
async def list_events(
    start_date: datetime = Query(..., description="Start of date range (ISO format)"),
    end_date: datetime = Query(..., description="End of date range (ISO format)"),
    calendar_id: str | None = Query(None, description="Filter by calendar"),
    account_id: str | None = Query(None, description="Filter by account"),
    service: CalendarService = Depends(get_calendar_service),
):
    """
    Get calendar events within a date range.
    
    Returns events from all visible calendars, or a specific calendar if specified.
    """
    try:
        events = await service.get_events(
            start_date=start_date,
            end_date=end_date,
            calendar_id=calendar_id,
        )
        return [
            EventResponse(
                id=evt.id,
                calendar_id=evt.calendar_id,
                subject=evt.subject,
                body_preview=evt.body_preview,
                start=evt.start,
                end=evt.end,
                time_zone=evt.time_zone,
                location=evt.location,
                is_all_day=evt.is_all_day,
                is_recurring=evt.is_recurring,
                organizer=evt.organizer,
                attendees=evt.attendees,
                response_status=evt.response_status,
                web_link=evt.web_link,
                is_online_meeting=evt.is_online_meeting,
                online_meeting_url=evt.online_meeting_url,
            )
            for evt in events
        ]
    except Exception as e:
        logger.error("Failed to list events", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to list events")


@router.get("/events/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: str,
    calendar_id: str | None = Query(None),
    service: CalendarService = Depends(get_calendar_service),
):
    """
    Get a specific calendar event.
    """
    try:
        event = await service.get_event(event_id, calendar_id=calendar_id)
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        
        return EventResponse(
            id=event.id,
            calendar_id=event.calendar_id,
            subject=event.subject,
            body_preview=event.body_preview,
            body_content=event.body_content,
            start=event.start,
            end=event.end,
            time_zone=event.time_zone,
            location=event.location,
            is_all_day=event.is_all_day,
            is_recurring=event.is_recurring,
            organizer=event.organizer,
            attendees=event.attendees,
            response_status=event.response_status,
            web_link=event.web_link,
            is_online_meeting=event.is_online_meeting,
            online_meeting_url=event.online_meeting_url,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get event", event_id=event_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get event")


@router.post("/events", response_model=EventResponse, status_code=201)
async def create_event(
    request: CreateEventRequest,
    service: CalendarService = Depends(get_calendar_service),
):
    """
    Create a new calendar event.
    """
    try:
        event = await service.create_event(
            calendar_id=request.calendar_id,
            subject=request.subject,
            body=request.body,
            start=request.start.date_time,
            end=request.end.date_time,
            time_zone=request.start.time_zone,
            location=request.location.get("displayName") if request.location else None,
            attendees=[
                {"email": a.email, "name": a.name, "type": a.type}
                for a in (request.attendees or [])
            ],
            is_all_day=request.is_all_day,
            recurrence=request.recurrence,
            is_online_meeting=request.is_online_meeting,
        )
        
        return EventResponse(
            id=event.id,
            calendar_id=event.calendar_id,
            subject=event.subject,
            start=event.start,
            end=event.end,
            time_zone=event.time_zone,
            location=event.location,
            is_all_day=event.is_all_day,
            attendees=event.attendees,
            is_online_meeting=event.is_online_meeting,
            online_meeting_url=event.online_meeting_url,
        )
    except Exception as e:
        logger.error("Failed to create event", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to create event")


@router.patch("/events/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: str,
    request: UpdateEventRequest,
    calendar_id: str | None = Query(None),
    service: CalendarService = Depends(get_calendar_service),
):
    """
    Update an existing calendar event.
    """
    try:
        event = await service.update_event(
            event_id=event_id,
            calendar_id=calendar_id,
            subject=request.subject,
            body=request.body,
            start=request.start.date_time if request.start else None,
            end=request.end.date_time if request.end else None,
            time_zone=request.start.time_zone if request.start else None,
            location=request.location.get("displayName") if request.location else None,
            attendees=[
                {"email": a.email, "name": a.name, "type": a.type}
                for a in (request.attendees or [])
            ] if request.attendees else None,
            is_all_day=request.is_all_day,
        )
        
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        
        return EventResponse(
            id=event.id,
            calendar_id=event.calendar_id,
            subject=event.subject,
            start=event.start,
            end=event.end,
            time_zone=event.time_zone,
            location=event.location,
            is_all_day=event.is_all_day,
            attendees=event.attendees,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update event", event_id=event_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to update event")


@router.delete("/events/{event_id}")
async def delete_event(
    event_id: str,
    calendar_id: str | None = Query(None),
    service: CalendarService = Depends(get_calendar_service),
):
    """
    Delete a calendar event.
    """
    try:
        success = await service.delete_event(event_id, calendar_id=calendar_id)
        if not success:
            raise HTTPException(status_code=404, detail="Event not found")
        return {"success": True, "message": "Event deleted"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete event", event_id=event_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to delete event")


@router.post("/events/{event_id}/accept")
async def accept_event(
    event_id: str,
    request: RespondToEventRequest | None = None,
    service: CalendarService = Depends(get_calendar_service),
):
    """
    Accept a meeting invitation.
    """
    try:
        success = await service.respond_to_event(
            event_id=event_id,
            response="accepted",
            comment=request.comment if request else None,
            send_response=request.send_response if request else True,
        )
        return {"success": success, "response": "accepted"}
    except Exception as e:
        logger.error("Failed to accept event", event_id=event_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to accept event")


@router.post("/events/{event_id}/decline")
async def decline_event(
    event_id: str,
    request: RespondToEventRequest | None = None,
    service: CalendarService = Depends(get_calendar_service),
):
    """
    Decline a meeting invitation.
    """
    try:
        success = await service.respond_to_event(
            event_id=event_id,
            response="declined",
            comment=request.comment if request else None,
            send_response=request.send_response if request else True,
        )
        return {"success": success, "response": "declined"}
    except Exception as e:
        logger.error("Failed to decline event", event_id=event_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to decline event")


@router.post("/events/{event_id}/tentative")
async def tentative_event(
    event_id: str,
    request: RespondToEventRequest | None = None,
    service: CalendarService = Depends(get_calendar_service),
):
    """
    Tentatively accept a meeting invitation.
    """
    try:
        success = await service.respond_to_event(
            event_id=event_id,
            response="tentativelyAccepted",
            comment=request.comment if request else None,
            send_response=request.send_response if request else True,
        )
        return {"success": success, "response": "tentative"}
    except Exception as e:
        logger.error("Failed to tentatively accept event", event_id=event_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to respond to event")


@router.get("/today")
async def get_today_events(
    service: CalendarService = Depends(get_calendar_service),
):
    """
    Get all events for today.
    
    Convenience endpoint for dashboard/overview.
    """
    now = datetime.now(timezone.utc)
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = start_of_day + timedelta(days=1)
    
    try:
        events = await service.get_events(
            start_date=start_of_day,
            end_date=end_of_day,
        )
        return {
            "date": start_of_day.date().isoformat(),
            "count": len(events),
            "events": [
                {
                    "id": evt.id,
                    "subject": evt.subject,
                    "start": evt.start.isoformat(),
                    "end": evt.end.isoformat(),
                    "location": evt.location,
                    "is_all_day": evt.is_all_day,
                }
                for evt in events
            ],
        }
    except Exception as e:
        logger.error("Failed to get today's events", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get events")


@router.get("/upcoming")
async def get_upcoming_events(
    hours: int = Query(24, description="Number of hours to look ahead"),
    limit: int = Query(10, description="Maximum number of events"),
    service: CalendarService = Depends(get_calendar_service),
):
    """
    Get upcoming events.
    
    Convenience endpoint for notifications/reminders.
    """
    now = datetime.now(timezone.utc)
    end = now + timedelta(hours=hours)
    
    try:
        events = await service.get_events(
            start_date=now,
            end_date=end,
        )
        # Sort by start time and limit
        events = sorted(events, key=lambda e: e.start)[:limit]
        
        return {
            "until": end.isoformat(),
            "count": len(events),
            "events": [
                {
                    "id": evt.id,
                    "subject": evt.subject,
                    "start": evt.start.isoformat(),
                    "end": evt.end.isoformat(),
                    "location": evt.location,
                    "minutes_until": int((evt.start - now).total_seconds() / 60),
                }
                for evt in events
            ],
        }
    except Exception as e:
        logger.error("Failed to get upcoming events", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get events")
