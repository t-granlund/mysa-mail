"""RSS/Atom briefing source for news-style sections."""

from dataclasses import dataclass
from datetime import date
from email.utils import parsedate_to_datetime
from html import unescape
from typing import Any
from xml.etree import ElementTree as ET

import httpx
from pydantic import HttpUrl

from mysa_mail.briefing.models import (
    BriefingItem,
    BriefingPriority,
    BriefingSection,
    BriefingSlot,
    BriefingSourceResult,
    BriefingWarning,
    SourceHealth,
    SourceMeta,
)
from mysa_mail.briefing.protocol import BriefingSource


@dataclass(frozen=True)
class RssFeedConfig:
    """Configuration for one RSS/Atom feed."""

    name: str
    url: str
    category: str
    enabled: bool = True
    limit: int = 5


class RssBriefingSource(BriefingSource):
    """Collect news items from RSS/Atom feeds.

    This is intentionally a small v1 parser using stdlib XML. If feeds get too
    weird, *then* we add feedparser. Dependencies are not Pokemon, we do not
    need to catch them all.
    """

    def __init__(
        self,
        feeds: list[RssFeedConfig],
        *,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.feeds = feeds
        self._client = client

    @property
    def name(self) -> str:
        return "news.rss"

    async def collect(
        self,
        *,
        briefing_date: date,
        slot: BriefingSlot,
        context: dict[str, Any] | None = None,
    ) -> BriefingSourceResult:
        """Fetch enabled feeds and group items by category section."""
        del briefing_date, slot, context
        by_category: dict[str, list[BriefingItem]] = {}
        warnings: list[BriefingWarning] = []

        for feed in [f for f in self.feeds if f.enabled]:
            try:
                text = await self._fetch(feed.url)
                items = parse_feed(text, feed=feed)
                by_category.setdefault(feed.category, []).extend(items[: feed.limit])
            except Exception as exc:  # noqa: BLE001 - per-feed isolation
                warnings.append(
                    BriefingWarning(
                        source=self.name,
                        message=f"Failed to fetch RSS feed: {feed.name}",
                        error_code="RSS_FEED_FAILED",
                        details={"feed": feed.name, "error_type": type(exc).__name__},
                    )
                )

        sections = [
            BriefingSection(
                id=f"news_{category}",
                title=_category_title(category),
                icon=_category_icon(category),
                items=items,
                collapsed_by_default=category not in {"ai", "walmart", "nwa"},
                metadata={"category": category},
            )
            for category, items in sorted(by_category.items())
            if items
        ]
        health = SourceHealth.PARTIAL if warnings and sections else SourceHealth.OK
        if warnings and not sections:
            health = SourceHealth.FAILED

        return BriefingSourceResult(
            source_name=self.name,
            health=health,
            sections=sections,
            warnings=warnings,
        )

    async def _fetch(self, url: str) -> str:
        headers = {"User-Agent": "mysa-mail/0.1 personal-briefing"}
        if self._client is not None:
            response = await self._client.get(url, headers=headers)
            response.raise_for_status()
            return response.text

        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.text


def parse_feed(text: str, *, feed: RssFeedConfig) -> list[BriefingItem]:
    """Parse RSS 2.0 or Atom text into briefing items."""
    root = ET.fromstring(text)
    if _local_name(root.tag) == "feed":
        return _parse_atom(root, feed=feed)
    return _parse_rss(root, feed=feed)


def _parse_rss(root: ET.Element, *, feed: RssFeedConfig) -> list[BriefingItem]:
    channel = root.find("channel")
    if channel is None:
        return []

    items: list[BriefingItem] = []
    for node in channel.findall("item"):
        title = _text(node, "title", default="Untitled")
        description = _truncate(_strip_html(_text(node, "description", default="")), limit=300)
        link = _text(node, "link", default="")
        published = _parse_date(_text(node, "pubDate", default=""))
        items.append(_item(title, description, link, feed, published))
    return items


def _parse_atom(root: ET.Element, *, feed: RssFeedConfig) -> list[BriefingItem]:
    items: list[BriefingItem] = []
    for entry in [child for child in root if _local_name(child.tag) == "entry"]:
        title = _child_text(entry, "title", default="Untitled")
        summary = _child_text(entry, "summary", default="") or _child_text(
            entry, "content", default=""
        )
        link = _atom_link(entry)
        published = _parse_date(
            _child_text(entry, "published", default="")
            or _child_text(entry, "updated", default="")
        )
        items.append(_item(title, _truncate(_strip_html(summary), limit=300), link, feed, published))
    return items


def _item(
    title: str,
    summary: str,
    link: str,
    feed: RssFeedConfig,
    published: Any,
) -> BriefingItem:
    return BriefingItem(
        headline=unescape(title).strip() or "Untitled",
        summary=summary,
        why_it_matters=_why_it_matters(feed.category),
        priority=_priority(feed.category),
        source=SourceMeta(
            name=feed.name,
            url=_http_url_or_none(link),
            published_at=published,
        ),
        metadata={"category": feed.category, "feed": feed.name},
    )


def _text(node: ET.Element, tag: str, *, default: str) -> str:
    found = node.find(tag)
    return found.text.strip() if found is not None and found.text else default


def _child_text(node: ET.Element, local_name: str, *, default: str) -> str:
    for child in node:
        if _local_name(child.tag) == local_name and child.text:
            return child.text.strip()
    return default


def _atom_link(node: ET.Element) -> str:
    for child in node:
        if _local_name(child.tag) == "link":
            href = child.attrib.get("href")
            if href:
                return href
    return ""


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _parse_date(value: str) -> Any:
    if not value:
        return None
    try:
        return parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError):
        try:
            from datetime import datetime

            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None


def _strip_html(value: str) -> str:
    output: list[str] = []
    in_tag = False
    for char in unescape(value):
        if char == "<":
            in_tag = True
            continue
        if char == ">":
            in_tag = False
            continue
        if not in_tag:
            output.append(char)
    return " ".join("".join(output).split())


def _truncate(value: str, *, limit: int) -> str:
    if len(value) <= limit:
        return value
    return value[:limit].rstrip() + "..."


def _http_url_or_none(value: str) -> HttpUrl | None:
    if not value or value == "#":
        return None
    try:
        return HttpUrl(value)
    except ValueError:
        return None


def _category_title(category: str) -> str:
    return {
        "ai": "AI & Tech Developments",
        "tech": "AI & Tech Developments",
        "nwa": "Northwest Arkansas Local",
        "walmart": "Walmart Updates",
    }.get(category, category.replace("_", " ").title())


def _category_icon(category: str) -> str:
    return {"ai": "🤖", "tech": "🤖", "nwa": "🌳", "walmart": "🛒"}.get(category, "📰")


def _why_it_matters(category: str) -> str | None:
    return {
        "ai": "AI/platform changes can create practical automation advantages or outage risks.",
        "tech": "Tooling and infrastructure shifts can affect personal and work systems.",
        "nwa": "Local updates can affect errands, family plans, and quality of life nearby.",
        "walmart": "Walmart updates may signal retail-tech, operational, or local economic changes.",
    }.get(category)


def _priority(category: str) -> BriefingPriority:
    if category in {"ai", "walmart"}:
        return BriefingPriority.MEDIUM
    return BriefingPriority.LOW
