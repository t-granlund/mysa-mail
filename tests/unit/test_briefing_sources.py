"""Tests for low-risk News-Household source ports."""

from datetime import date

import httpx
import pytest

from mysa_mail.briefing import BriefingPriority, BriefingSlot, SourceHealth
from mysa_mail.briefing.sources.rss import RssBriefingSource, RssFeedConfig, parse_feed
from mysa_mail.briefing.sources.weather import OpenMeteoWeatherSource, weather_code_to_text


@pytest.mark.parametrize(
    ("code", "label"),
    [
        (0, "Clear sky"),
        (2, "Partly cloudy"),
        (61, "Slight rain"),
        (95, "Thunderstorm"),
        (999, "Unknown"),
    ],
)
def test_weather_code_mapping(code: int, label: str) -> None:
    """Parity with News-Household's WMO mapping."""
    assert weather_code_to_text(code) == label


async def test_weather_source_collects_current_conditions() -> None:
    """Open-Meteo response maps to a Weather section."""

    def handler(request: httpx.Request) -> httpx.Response:
        assert "temperature_unit=fahrenheit" in str(request.url)
        return httpx.Response(
            200,
            json={
                "current": {"temperature_2m": 72.4, "weather_code": 2},
                "daily": {
                    "temperature_2m_max": [80.1],
                    "temperature_2m_min": [61.9],
                    "precipitation_probability_max": [20],
                    "weather_code": [2],
                },
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        source = OpenMeteoWeatherSource(client=client)
        result = await source.collect(
            briefing_date=date(2026, 4, 30),
            slot=BriefingSlot.MORNING,
        )

    assert result.health == SourceHealth.OK
    section = result.sections[0]
    assert section.id == "weather"
    assert section.items[0].headline.startswith("72°F")
    assert section.items[0].metadata["condition"] == "Partly cloudy"


async def test_weather_source_returns_warning_on_failure() -> None:
    """Weather outage is a source warning, not a service crash."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="sad cloud")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        source = OpenMeteoWeatherSource(client=client)
        result = await source.collect(
            briefing_date=date(2026, 4, 30),
            slot=BriefingSlot.MORNING,
        )

    assert result.health == SourceHealth.FAILED
    assert result.warnings[0].error_code == "WEATHER_FAILED"


def test_parse_rss_feed() -> None:
    """RSS 2.0 feed parsing creates briefing items."""
    xml = """
    <rss version="2.0">
      <channel>
        <title>Example Feed</title>
        <item>
          <title>OpenAI ships something</title>
          <description><![CDATA[<p>Useful platform change.</p>]]></description>
          <link>https://example.com/openai</link>
          <pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate>
        </item>
      </channel>
    </rss>
    """
    items = parse_feed(
        xml,
        feed=RssFeedConfig(
            name="Example Feed",
            url="https://example.com/feed.xml",
            category="ai",
        ),
    )

    assert len(items) == 1
    assert items[0].headline == "OpenAI ships something"
    assert items[0].summary == "Useful platform change."
    assert items[0].priority == BriefingPriority.MEDIUM
    assert items[0].source is not None
    assert str(items[0].source.url) == "https://example.com/openai"


def test_parse_atom_feed() -> None:
    """Atom feed parsing supports status feeds like Anthropic."""
    xml = """
    <feed xmlns="http://www.w3.org/2005/Atom">
      <title>Status</title>
      <entry>
        <title>Resolved incident</title>
        <summary>Everything is fine now.</summary>
        <link href="https://status.example.com/1" />
        <updated>2024-01-01T00:00:00Z</updated>
      </entry>
    </feed>
    """
    items = parse_feed(
        xml,
        feed=RssFeedConfig(
            name="Status",
            url="https://status.example.com/history.atom",
            category="tech",
        ),
    )

    assert len(items) == 1
    assert items[0].headline == "Resolved incident"
    assert items[0].source is not None
    assert str(items[0].source.url) == "https://status.example.com/1"


async def test_rss_source_partial_failure_still_returns_good_feed() -> None:
    """One broken RSS feed should not trash the whole briefing."""

    def handler(request: httpx.Request) -> httpx.Response:
        if "good" in str(request.url):
            return httpx.Response(
                200,
                text="""
                <rss version="2.0"><channel><title>Good</title>
                  <item><title>Good news</title><description>Nice.</description></item>
                </channel></rss>
                """,
            )
        return httpx.Response(500, text="nope")

    feeds = [
        RssFeedConfig(name="Good", url="https://feeds.example/good", category="nwa"),
        RssFeedConfig(name="Bad", url="https://feeds.example/bad", category="nwa"),
    ]
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        source = RssBriefingSource(feeds, client=client)
        result = await source.collect(
            briefing_date=date(2026, 4, 30),
            slot=BriefingSlot.AFTERNOON,
        )

    assert result.health == SourceHealth.PARTIAL
    assert result.sections[0].id == "news_nwa"
    assert result.sections[0].items[0].headline == "Good news"
    assert result.warnings[0].error_code == "RSS_FEED_FAILED"
