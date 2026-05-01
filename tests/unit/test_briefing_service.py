"""Tests for the Python-native briefing contracts."""

from datetime import UTC, date, datetime
from typing import Any

from mysa_mail.briefing import (
    BriefingItem,
    BriefingPriority,
    BriefingSection,
    BriefingService,
    BriefingSlot,
    BriefingSource,
    BriefingSourceResult,
    BriefingWarning,
    SourceHealth,
)


class StaticSource(BriefingSource):
    """Deterministic source for happy-path tests."""

    @property
    def name(self) -> str:
        return "static"

    async def collect(
        self,
        *,
        briefing_date: date,
        slot: BriefingSlot,
        context: dict[str, Any] | None = None,
    ) -> BriefingSourceResult:
        del briefing_date, slot, context
        return BriefingSourceResult(
            source_name=self.name,
            sections=[
                BriefingSection(
                    id="right_now",
                    title="Right Now",
                    icon="🔥",
                    items=[
                        BriefingItem(
                            headline="Coffee is required",
                            summary="The morning briefing is awake.",
                            why_it_matters="No caffeine, no architecture.",
                            recommended_action="Acquire coffee",
                            priority=BriefingPriority.HIGH,
                            is_new=True,
                        )
                    ],
                )
            ],
        )


class WarningSource(BriefingSource):
    """Source returning partial data with an explicit warning."""

    @property
    def name(self) -> str:
        return "warning"

    async def collect(
        self,
        *,
        briefing_date: date,
        slot: BriefingSlot,
        context: dict[str, Any] | None = None,
    ) -> BriefingSourceResult:
        del briefing_date, slot, context
        return BriefingSourceResult(
            source_name=self.name,
            health=SourceHealth.PARTIAL,
            warnings=[
                BriefingWarning(
                    source=self.name,
                    message="One feed timed out",
                    error_code="FEED_TIMEOUT",
                )
            ],
        )


class ExplodingSource(BriefingSource):
    """Source that raises, proving partial-failure isolation."""

    @property
    def name(self) -> str:
        return "kaboom"

    async def collect(
        self,
        *,
        briefing_date: date,
        slot: BriefingSlot,
        context: dict[str, Any] | None = None,
    ) -> BriefingSourceResult:
        del briefing_date, slot, context
        raise RuntimeError("boom")


async def test_generate_assembles_sections() -> None:
    """Happy path: sections flow from source into briefing."""
    service = BriefingService([StaticSource()])
    briefing = await service.generate(
        slot=BriefingSlot.MORNING,
        briefing_date=date(2026, 4, 30),
        user_id="tyler",
    )

    assert briefing.title == "Morning Briefing"
    assert briefing.item_count == 1
    assert briefing.sections[0].highest_priority == BriefingPriority.HIGH
    assert briefing.sections[0].items[0].has_action is True
    assert briefing.idempotency_key == "briefing:tyler:2026-04-30:morning"


async def test_generate_preserves_source_warnings() -> None:
    """Source warnings are carried to the final briefing."""
    service = BriefingService([WarningSource()])
    briefing = await service.generate(slot=BriefingSlot.AFTERNOON)

    assert briefing.has_warnings is True
    assert briefing.warnings[0].error_code == "FEED_TIMEOUT"


async def test_generate_isolates_exploding_source() -> None:
    """One bad source does not kill the whole briefing."""
    service = BriefingService([ExplodingSource(), StaticSource()])
    briefing = await service.generate(slot=BriefingSlot.EVENING)

    assert briefing.item_count == 1
    assert any(w.source == "kaboom" for w in briefing.warnings)
    assert any(w.error_code == "SOURCE_FAILED" for w in briefing.warnings)


def test_briefing_models_are_json_round_trippable() -> None:
    """Briefing payloads must be durable-storage friendly."""
    item = BriefingItem(
        headline="Walmart robotics update",
        summary="A relevant retail-tech item.",
        priority=BriefingPriority.MEDIUM,
    )
    section = BriefingSection(id="walmart", title="Walmart", items=[item])

    payload = section.model_dump(mode="json")
    restored = BriefingSection.model_validate(payload)

    assert restored == section


def test_briefing_run_dates_are_timezone_aware() -> None:
    """Operational timestamps default to timezone-aware UTC datetimes."""
    result = BriefingSourceResult(source_name="x")
    assert result.fetched_at.tzinfo is not None
    assert result.fetched_at.tzinfo == UTC
    assert result.fetched_at <= datetime.now(UTC)
