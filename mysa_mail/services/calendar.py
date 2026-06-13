"""Calendar service stub — Microsoft provider removed.

Previously provided Microsoft Graph calendar operations.
Retained as a minimal shim so import sites don't break.
TODO: Re-implement on top of CalDAV for Apple/Google providers.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class CalendarServiceError(Exception):
    pass


class CalendarService:
    """Stub calendar service."""

    def __init__(self, auth: Any = None) -> None:
        pass

    async def close(self) -> None:
        pass

    async def __aenter__(self) -> "CalendarService":
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def get_calendars(self) -> list[dict[str, Any]]:
        raise CalendarServiceError("Calendar service is temporarily unavailable (Microsoft provider removed)")

    async def get_events(
        self,
        calendar_id: str = "default",
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        raise CalendarServiceError("Calendar service is temporarily unavailable (Microsoft provider removed)")

    async def create_event(self, event_data: dict[str, Any]) -> dict[str, Any]:
        raise CalendarServiceError("Calendar service is temporarily unavailable (Microsoft provider removed)")

    async def update_event(self, event_id: str, event_data: dict[str, Any]) -> dict[str, Any]:
        raise CalendarServiceError("Calendar service is temporarily unavailable (Microsoft provider removed)")

    async def delete_event(self, event_id: str, calendar_id: str = "default") -> None:
        raise CalendarServiceError("Calendar service is temporarily unavailable (Microsoft provider removed)")

    async def accept_event(self, event_id: str, calendar_id: str = "default", comment: str = "") -> dict[str, Any]:
        raise CalendarServiceError("Calendar service is temporarily unavailable (Microsoft provider removed)")

    async def decline_event(self, event_id: str, calendar_id: str = "default", comment: str = "") -> dict[str, Any]:
        raise CalendarServiceError("Calendar service is temporarily unavailable (Microsoft provider removed)")

    async def tentatively_accept_event(self, event_id: str, calendar_id: str = "default", comment: str = "") -> dict[str, Any]:
        raise CalendarServiceError("Calendar service is temporarily unavailable (Microsoft provider removed)")
