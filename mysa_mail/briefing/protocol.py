"""Source protocol for briefing collectors."""

from abc import ABC, abstractmethod
from datetime import date
from typing import Any

from mysa_mail.briefing.models import BriefingSlot, BriefingSourceResult


class BriefingSource(ABC):
    """Abstract source of one or more briefing sections.

    Sources should be small and boring: fetch data, map it to
    ``BriefingSection``/``BriefingItem``, and return warnings instead of
    exploding the whole briefing whenever possible. The service orchestrator
    enforces partial-failure behavior around truly unexpected exceptions.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Stable source name used in logs, warnings, and parity reports."""

    @abstractmethod
    async def collect(
        self,
        *,
        briefing_date: date,
        slot: BriefingSlot,
        context: dict[str, Any] | None = None,
    ) -> BriefingSourceResult:
        """Collect sections for one briefing run."""
