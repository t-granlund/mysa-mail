"""Default briefing source configuration and sample data.

These defaults preserve the News-Household intent while keeping config out of
CLI command glue. Later this can move to DB-backed user settings. For now:
boring constants, typed factories, no YAML spelunking required.
"""

from collections.abc import Iterable
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from mysa_mail.briefing.models import (
    Briefing,
    BriefingItem,
    BriefingPriority,
    BriefingSection,
    BriefingSlot,
)
from mysa_mail.briefing.protocol import BriefingSource
from mysa_mail.briefing.service import BriefingService
from mysa_mail.briefing.sources.rss import RssBriefingSource, RssFeedConfig
from mysa_mail.briefing.sources.weather import OpenMeteoWeatherSource

BELLA_VISTA_LATITUDE = 36.4818
BELLA_VISTA_LONGITUDE = -94.2730
BELLA_VISTA_TIMEZONE = "America/Chicago"
DEFAULT_LOCATION_NAME = "Bella Vista, AR"
DEFAULT_ARCHIVE_KEEP_COUNT = 90
DEFAULT_OUTPUT_DIR = "~/Library/Mobile Documents/com~apple~CloudDocs/Briefings"

DEFAULT_RSS_FEEDS: tuple[RssFeedConfig, ...] = (
    # Northwest Arkansas local news
    RssFeedConfig(
        name="Talk Business & Politics",
        url="https://talkbusiness.net/feed/",
        category="nwa",
    ),
    RssFeedConfig(
        name="4029 TV News",
        url="https://www.4029tv.com/article/rss/3616944",
        category="nwa",
    ),
    RssFeedConfig(
        name="NWA Democrat-Gazette",
        url="https://www.nwaonline.com/rss/headlines/",
        category="nwa",
    ),
    # AI / Tech status feeds
    RssFeedConfig(
        name="OpenAI Status",
        url="https://status.openai.com/history.rss",
        category="ai",
    ),
    RssFeedConfig(
        name="Anthropic Status",
        url="https://status.anthropic.com/history.atom",
        category="ai",
    ),
    RssFeedConfig(
        name="GitHub Status",
        url="https://www.githubstatus.com/history.rss",
        category="ai",
    ),
    # General tech news
    RssFeedConfig(name="TechCrunch", url="https://techcrunch.com/feed/", category="tech"),
    RssFeedConfig(name="Hacker News", url="https://news.ycombinator.com/rss", category="tech"),
)


def current_slot(now: datetime | None = None) -> BriefingSlot:
    """Infer briefing slot from Central Time."""
    central = ZoneInfo(BELLA_VISTA_TIMEZONE)
    current = (now or datetime.now(central)).astimezone(central)
    if current.hour < 12:
        return BriefingSlot.MORNING
    if current.hour < 18:
        return BriefingSlot.AFTERNOON
    return BriefingSlot.EVENING


def build_default_briefing_service(
    *,
    include_weather: bool = True,
    include_news: bool = True,
    extra_sources: Iterable[BriefingSource] | None = None,
) -> BriefingService:
    """Build the live default briefing service."""
    sources: list[BriefingSource] = []
    if include_weather:
        sources.append(
            OpenMeteoWeatherSource(
                latitude=BELLA_VISTA_LATITUDE,
                longitude=BELLA_VISTA_LONGITUDE,
                location_name=DEFAULT_LOCATION_NAME,
                timezone=BELLA_VISTA_TIMEZONE,
            )
        )
    if include_news:
        sources.append(RssBriefingSource(list(DEFAULT_RSS_FEEDS)))
    if extra_sources:
        sources.extend(extra_sources)
    return BriefingService(sources)


def sample_briefing(
    *,
    slot: BriefingSlot = BriefingSlot.MORNING,
    briefing_date: date | None = None,
    user_id: str = "tyler",
) -> Briefing:
    """Deterministic sample briefing for CLI smoke tests and demos."""
    run_date = briefing_date or datetime.now(UTC).date()
    return Briefing(
        user_id=user_id,
        briefing_date=run_date,
        slot=slot,
        generated_at=_slot_generated_at(run_date, slot),
        title={
            BriefingSlot.MORNING: "Morning Briefing",
            BriefingSlot.AFTERNOON: "Afternoon Briefing",
            BriefingSlot.EVENING: "Evening Briefing",
        }[slot],
        sections=[
            BriefingSection(
                id="right_now",
                title="Right Now / What Matters Most",
                icon="🔥",
                items=[
                    BriefingItem(
                        headline="Briefing engine is alive",
                        summary="Python-native briefing generation is producing static output.",
                        why_it_matters="This proves News-Household can be absorbed without keeping Rust in the critical path.",
                        recommended_action="Open Current.html and verify the artifact feels useful.",
                        priority=BriefingPriority.HIGH,
                        is_new=True,
                    )
                ],
            ),
            BriefingSection(
                id="calendar_today",
                title="Calendar & Schedule",
                icon="📅",
                items=[
                    BriefingItem(
                        headline="9:00 AM–9:30 AM: Focus planning block",
                        summary="Personal calendar",
                        why_it_matters="Protecting the first focus block keeps the day from getting hijacked by inbox chaos.",
                        recommended_action="Review the Right Now section before this block starts.",
                        priority=BriefingPriority.MEDIUM,
                    )
                ],
            ),
            BriefingSection(
                id="reminders_today",
                title="Due Today",
                icon="✅",
                items=[
                    BriefingItem(
                        headline="Check school/family logistics",
                        summary="Sample reminder from the future Reminders source.",
                        why_it_matters="Household friction compounds fast if family logistics are missed.",
                        recommended_action="Confirm pickup/dropoff expectations before lunch.",
                        priority=BriefingPriority.MEDIUM,
                    )
                ],
            ),
            BriefingSection(
                id="email_urgent",
                title="Urgent Email",
                icon="🔥",
                items=[
                    BriefingItem(
                        headline="Ops: Production-style signals are now first-class",
                        summary="Email intelligence can feed the same briefing surface as weather/news/calendar.",
                        why_it_matters="The merged product can surface work, home, and external intelligence in one scan.",
                        recommended_action="Wire live Graph-backed email intelligence after source parity stabilizes.",
                        priority=BriefingPriority.HIGH,
                    )
                ],
            ),
            BriefingSection(
                id="weather",
                title="Weather",
                icon="☀️",
                items=[
                    BriefingItem(
                        headline="72°F and partly cloudy in Bella Vista",
                        summary="High 80°F · Low 62°F · Precipitation 20%",
                        why_it_matters="Good conditions for errands, school runs, and outdoor plans.",
                        priority=BriefingPriority.LOW,
                    )
                ],
            ),
            BriefingSection(
                id="ai",
                title="AI & Tech Developments",
                icon="🤖",
                items=[
                    BriefingItem(
                        headline="Platform status feeds are wired for briefing ingestion",
                        summary="OpenAI, Anthropic, GitHub, TechCrunch, and Hacker News are configured as default feeds.",
                        why_it_matters="Status and release signals can surface practical tooling advantages or outage risks.",
                        recommended_action="Run live generation once network access and feed validation are acceptable.",
                        priority=BriefingPriority.MEDIUM,
                    )
                ],
            ),
            BriefingSection(
                id="nwa",
                title="Northwest Arkansas Local",
                icon="🌳",
                items=[
                    BriefingItem(
                        headline="NWA local feeds are ready for live validation",
                        summary="Talk Business, 4029, and NWA Democrat-Gazette are configured.",
                        why_it_matters="Local signal helps planning around community events, roads, business openings, and family activities.",
                        priority=BriefingPriority.LOW,
                    )
                ],
            ),
            BriefingSection(
                id="walmart",
                title="Walmart Updates",
                icon="🛒",
                items=[
                    BriefingItem(
                        headline="Walmart section awaits dedicated high-signal sources",
                        summary="The briefing contract supports Walmart strategic/retail-tech intelligence as its own section.",
                        why_it_matters="Walmart moves can matter locally and strategically for enterprise retail-tech awareness.",
                        recommended_action="Add curated Walmart feeds or a targeted search source next.",
                        priority=BriefingPriority.MEDIUM,
                    )
                ],
            ),
        ],
    )


def _slot_generated_at(run_date: date, slot: BriefingSlot) -> datetime:
    hour = {
        BriefingSlot.MORNING: 9,
        BriefingSlot.AFTERNOON: 14,
        BriefingSlot.EVENING: 22,
    }[slot]
    return datetime(run_date.year, run_date.month, run_date.day, hour, 0, tzinfo=UTC)
