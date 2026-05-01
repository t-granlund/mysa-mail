"""Golden-master parity helpers for News-Household absorption.

The Rust generator stays useful as an oracle while we port sources. These
helpers compare stable briefing content while ignoring expected runtime noise
(UUIDs, generated timestamps, fetched timestamps). No clever magic. Clever
comparison code is where bugs go to wear fake mustaches.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from mysa_mail.briefing.models import Briefing


class ParityDiff(BaseModel):
    """Single content difference between two briefing payloads."""

    model_config = ConfigDict(frozen=True)

    path: str
    expected: Any = None
    actual: Any = None


class ParityReport(BaseModel):
    """Result of comparing two normalized briefing payloads."""

    model_config = ConfigDict(frozen=True)

    passed: bool
    diffs: list[ParityDiff] = Field(default_factory=list)


def normalize_briefing(value: Briefing | dict[str, Any]) -> dict[str, Any]:
    """Normalize a briefing for golden-master comparison.

    Accepts either our typed Python ``Briefing`` or a dict produced by a legacy
    fixture/export. The returned shape is intentionally small and stable.
    """
    data = value.model_dump(mode="json") if isinstance(value, Briefing) else value
    return {
        "schema_version": data.get("schema_version"),
        "user_id": data.get("user_id"),
        "briefing_date": data.get("briefing_date"),
        "slot": data.get("slot"),
        "title": data.get("title"),
        "sections": [_normalize_section(s) for s in data.get("sections", [])],
        "warnings": [_normalize_warning(w) for w in data.get("warnings", [])],
    }


def compare_briefings(
    expected: Briefing | dict[str, Any],
    actual: Briefing | dict[str, Any],
) -> ParityReport:
    """Compare two briefing payloads after normalization."""
    left = normalize_briefing(expected)
    right = normalize_briefing(actual)
    diffs: list[ParityDiff] = []
    _walk(left, right, path="$", diffs=diffs)
    return ParityReport(passed=not diffs, diffs=diffs)


def _normalize_section(section: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": section.get("id"),
        "title": section.get("title"),
        "icon": section.get("icon"),
        "description": section.get("description"),
        "collapsed_by_default": section.get("collapsed_by_default", False),
        "items": [_normalize_item(i) for i in section.get("items", [])],
    }


def _normalize_item(item: dict[str, Any]) -> dict[str, Any]:
    source = item.get("source") or {}
    return {
        "headline": item.get("headline"),
        "summary": item.get("summary", ""),
        "why_it_matters": item.get("why_it_matters"),
        "recommended_action": item.get("recommended_action"),
        "priority": item.get("priority"),
        "source": (
            {
                "name": source.get("name"),
                "url": source.get("url"),
                "published_at": source.get("published_at"),
            }
            if source
            else None
        ),
        "metadata": item.get("metadata", {}),
    }


def _normalize_warning(warning: dict[str, Any]) -> dict[str, Any]:
    return {
        "source": warning.get("source"),
        "message": warning.get("message"),
        "error_code": warning.get("error_code"),
    }


def _walk(
    expected: Any,
    actual: Any,
    *,
    path: str,
    diffs: list[ParityDiff],
) -> None:
    if type(expected) is not type(actual):
        diffs.append(ParityDiff(path=path, expected=expected, actual=actual))
        return

    if isinstance(expected, dict):
        keys = sorted(set(expected) | set(actual))
        for key in keys:
            _walk(expected.get(key), actual.get(key), path=f"{path}.{key}", diffs=diffs)
        return

    if isinstance(expected, list):
        if len(expected) != len(actual):
            diffs.append(
                ParityDiff(path=f"{path}.length", expected=len(expected), actual=len(actual))
            )
        for index, (left, right) in enumerate(zip(expected, actual, strict=False)):
            _walk(left, right, path=f"{path}[{index}]", diffs=diffs)
        return

    if expected != actual:
        diffs.append(ParityDiff(path=path, expected=expected, actual=actual))
