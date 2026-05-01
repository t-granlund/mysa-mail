"""Tests for static briefing rendering/export."""

from datetime import UTC, date, datetime

import pytest

from mysa_mail.briefing import (
    Briefing,
    BriefingItem,
    BriefingPriority,
    BriefingSection,
    BriefingSlot,
    BriefingWarning,
    StaticBriefingExporter,
    archive_filename,
    render_briefing_html,
)
from mysa_mail.briefing.export import cleanup_old_briefings


def _briefing() -> Briefing:
    return Briefing(
        user_id="tyler",
        briefing_date=date(2026, 4, 30),
        slot=BriefingSlot.MORNING,
        generated_at=datetime(2026, 4, 30, 9, 0, tzinfo=UTC),
        title="Morning Briefing",
        sections=[
            BriefingSection(
                id="right_now",
                title="Right Now",
                icon="🔥",
                items=[
                    BriefingItem(
                        headline="Calendar conflict at 2 PM",
                        summary="Two family events overlap.",
                        why_it_matters="Someone needs to move something before lunch.",
                        recommended_action="Resolve the conflict before noon.",
                        priority=BriefingPriority.HIGH,
                        is_new=True,
                    )
                ],
            )
        ],
        warnings=[
            BriefingWarning(
                source="news.rss",
                message="One RSS feed timed out",
                error_code="RSS_FEED_FAILED",
            )
        ],
    )


def test_render_briefing_html_contains_core_content() -> None:
    """Renderer outputs a complete static document with briefing content."""
    html = render_briefing_html(_briefing())

    assert html.startswith("<!DOCTYPE html>")
    assert "Morning Briefing" in html
    assert "Calendar conflict at 2 PM" in html
    assert "Why it matters" in html
    assert "Recommended action" in html
    assert "Partial briefing" in html
    assert "briefing:tyler:2026-04-30:morning" in html


def test_render_briefing_html_escapes_user_content() -> None:
    """Static export must not blindly inject HTML from sources."""
    briefing = Briefing(
        slot=BriefingSlot.MORNING,
        sections=[
            BriefingSection(
                id="x",
                title="Unsafe",
                items=[BriefingItem(headline="<script>alert('nope')</script>")],
            )
        ],
    )

    html = render_briefing_html(briefing)

    assert "<script>alert" not in html
    assert "&lt;script&gt;alert" in html


def test_archive_filename_matches_news_household_style() -> None:
    """Archive naming mirrors the Rust output style."""
    assert archive_filename(_briefing()) == "morning-2026-04-30-0900.html"


async def test_static_exporter_writes_archive_and_current(tmp_path) -> None:
    """Exporter writes timestamped archive and Current.html."""
    exporter = StaticBriefingExporter(tmp_path)

    result = await exporter.export_current(_briefing())

    assert result.archive_path.name == "morning-2026-04-30-0900.html"
    assert result.current_path.name == "Current.html"
    assert result.archive_path.read_text(encoding="utf-8") == result.current_path.read_text(
        encoding="utf-8"
    )
    assert not (tmp_path / "Current.tmp").exists()


async def test_static_exporter_cleanup_keeps_current(tmp_path) -> None:
    """Old archives are removed while Current.html survives."""
    exporter = StaticBriefingExporter(tmp_path)

    for hour in range(5):
        briefing = _briefing().model_copy(
            update={"generated_at": datetime(2026, 4, 30, hour, 0, tzinfo=UTC)}
        )
        await exporter.export_current(briefing)

    removed = cleanup_old_briefings(tmp_path, keep_count=2)

    assert removed == 3
    assert (tmp_path / "Current.html").exists()
    archives = [p for p in tmp_path.glob("*.html") if p.name != "Current.html"]
    assert len(archives) == 2


async def test_static_exporter_keep_count_option(tmp_path) -> None:
    """Exporter can cleanup as part of the export operation."""
    exporter = StaticBriefingExporter(tmp_path)

    for hour in range(3):
        briefing = _briefing().model_copy(
            update={"generated_at": datetime(2026, 4, 30, hour, 0, tzinfo=UTC)}
        )
        await exporter.export_current(briefing, keep_count=1)

    archives = [p for p in tmp_path.glob("*.html") if p.name != "Current.html"]
    assert len(archives) == 1
