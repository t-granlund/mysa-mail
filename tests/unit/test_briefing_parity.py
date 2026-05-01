"""Tests for golden-master briefing parity helpers."""

from datetime import date

from mysa_mail.briefing import Briefing, BriefingItem, BriefingSection, BriefingSlot
from mysa_mail.briefing.parity import compare_briefings, normalize_briefing


def _briefing(headline: str = "Hello") -> Briefing:
    return Briefing(
        user_id="tyler",
        briefing_date=date(2026, 4, 30),
        slot=BriefingSlot.MORNING,
        sections=[
            BriefingSection(
                id="weather",
                title="Weather",
                icon="☀️",
                items=[BriefingItem(headline=headline, summary="Nice day")],
            )
        ],
    )


def test_normalize_briefing_ignores_runtime_noise() -> None:
    """UUIDs and generated timestamps are intentionally excluded."""
    normalized = normalize_briefing(_briefing())

    assert "id" not in normalized
    assert "generated_at" not in normalized
    assert normalized["sections"][0]["items"][0]["headline"] == "Hello"


def test_compare_equal_briefings_passes() -> None:
    """Equivalent content passes even with different runtime IDs."""
    report = compare_briefings(_briefing(), _briefing())
    assert report.passed is True
    assert report.diffs == []


def test_compare_reports_path_to_difference() -> None:
    """Diffs point to the exact normalized path."""
    report = compare_briefings(_briefing("Expected"), _briefing("Actual"))

    assert report.passed is False
    assert report.diffs[0].path == "$.sections[0].items[0].headline"
    assert report.diffs[0].expected == "Expected"
    assert report.diffs[0].actual == "Actual"
