"""Briefing orchestration service.

Runs source collectors, isolates per-source failures, and assembles a single
``Briefing`` document. No scheduling, rendering, or delivery lives here — DRY,
YAGNI, and all that jazz.
"""

from collections.abc import Iterable
from datetime import UTC, date, datetime
from typing import Any

from mysa_mail.briefing.models import (
    Briefing,
    BriefingSlot,
    BriefingWarning,
    SourceHealth,
)
from mysa_mail.briefing.protocol import BriefingSource
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class BriefingService:
    """Generate typed briefings from pluggable sources."""

    def __init__(self, sources: Iterable[BriefingSource] | None = None) -> None:
        self._sources = list(sources or [])

    @property
    def source_names(self) -> list[str]:
        """Names of configured sources, useful for status/debug screens."""
        return [source.name for source in self._sources]

    async def generate(
        self,
        *,
        slot: BriefingSlot,
        briefing_date: date | None = None,
        user_id: str = "default",
        title: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> Briefing:
        """Generate a briefing while tolerating partial source failures.

        A broken RSS feed should not delete Tyler's morning, because that would
        be rude and also very silly.
        """
        run_date = briefing_date or datetime.now(UTC).date()
        sections = []
        warnings: list[BriefingWarning] = []

        for source in self._sources:
            try:
                result = await source.collect(
                    briefing_date=run_date,
                    slot=slot,
                    context=context,
                )
            except Exception as exc:  # noqa: BLE001 - source isolation boundary
                logger.exception("Briefing source failed", source=source.name)
                warnings.append(
                    BriefingWarning(
                        source=source.name,
                        message="Source failed while generating briefing",
                        error_code="SOURCE_FAILED",
                        details={"error_type": type(exc).__name__},
                    )
                )
                continue

            sections.extend(result.sections)
            warnings.extend(result.warnings)
            if result.health == SourceHealth.FAILED and not result.warnings:
                warnings.append(
                    BriefingWarning(
                        source=result.source_name,
                        message="Source reported failed health without details",
                        error_code="SOURCE_FAILED",
                    )
                )

        return Briefing(
            user_id=user_id,
            briefing_date=run_date,
            slot=slot,
            title=title or _default_title(slot),
            sections=sections,
            warnings=warnings,
        )


def _default_title(slot: BriefingSlot) -> str:
    """Human-friendly title by briefing slot."""
    return {
        BriefingSlot.MORNING: "Morning Briefing",
        BriefingSlot.AFTERNOON: "Afternoon Briefing",
        BriefingSlot.EVENING: "Evening Briefing",
    }[slot]
