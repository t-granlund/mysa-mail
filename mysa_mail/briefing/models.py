"""Typed briefing contracts for the News-Household absorption.

These models deliberately describe *what* a briefing is, not *how* a
particular source fetches data. That keeps source collectors swappable and
makes golden-master parity tests against the Rust implementation possible.
"""

from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, computed_field


BRIEFING_SCHEMA_VERSION = 1


class BriefingSlot(StrEnum):
    """The three daily News-Household briefing windows."""

    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"


class BriefingPriority(StrEnum):
    """User-facing urgency for a briefing item."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SourceHealth(StrEnum):
    """Collection result state for an individual source."""

    OK = "ok"
    PARTIAL = "partial"
    FAILED = "failed"
    SKIPPED = "skipped"


class BriefingWarning(BaseModel):
    """Non-fatal issue captured while generating a briefing."""

    model_config = ConfigDict(frozen=True)

    source: str
    message: str
    error_code: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class SourceMeta(BaseModel):
    """Optional provenance metadata for a briefing item."""

    model_config = ConfigDict(frozen=True)

    name: str
    url: HttpUrl | None = None
    published_at: datetime | None = None
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class BriefingItem(BaseModel):
    """Atomic card rendered in a briefing section."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: uuid4().hex)
    headline: str = Field(..., min_length=1)
    summary: str = Field(default="")
    why_it_matters: str | None = None
    recommended_action: str | None = None
    priority: BriefingPriority = BriefingPriority.LOW
    source: SourceMeta | None = None
    is_new: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def has_action(self) -> bool:
        """Whether this item includes a user-facing next step."""
        return bool(self.recommended_action)


class BriefingSection(BaseModel):
    """A named collection of briefing items."""

    model_config = ConfigDict(frozen=True)

    id: str
    title: str
    icon: str = "•"
    description: str | None = None
    items: list[BriefingItem] = Field(default_factory=list)
    collapsed_by_default: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def count(self) -> int:
        """Number of items in the section."""
        return len(self.items)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def highest_priority(self) -> BriefingPriority | None:
        """Highest priority among section items, if any."""
        if not self.items:
            return None
        order = {
            BriefingPriority.LOW: 0,
            BriefingPriority.MEDIUM: 1,
            BriefingPriority.HIGH: 2,
            BriefingPriority.CRITICAL: 3,
        }
        return max((item.priority for item in self.items), key=order.__getitem__)


class BriefingSourceResult(BaseModel):
    """Result returned by a single source collector."""

    model_config = ConfigDict(frozen=True)

    source_name: str
    health: SourceHealth = SourceHealth.OK
    sections: list[BriefingSection] = Field(default_factory=list)
    warnings: list[BriefingWarning] = Field(default_factory=list)
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = Field(default_factory=dict)


class Briefing(BaseModel):
    """Generated briefing document consumed by API, renderer, PWA, and export."""

    model_config = ConfigDict(frozen=True)

    schema_version: int = BRIEFING_SCHEMA_VERSION
    id: UUID = Field(default_factory=uuid4)
    user_id: str = "default"
    briefing_date: date = Field(default_factory=lambda: datetime.now(UTC).date())
    slot: BriefingSlot
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    title: str = "Today's Briefing"
    sections: list[BriefingSection] = Field(default_factory=list)
    warnings: list[BriefingWarning] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def idempotency_key(self) -> str:
        """Stable key for scheduled generation/replay deduplication."""
        return f"briefing:{self.user_id}:{self.briefing_date.isoformat()}:{self.slot.value}"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def item_count(self) -> int:
        """Total item count across all sections."""
        return sum(section.count for section in self.sections)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def has_warnings(self) -> bool:
        """Whether the briefing generated with partial failures."""
        return bool(self.warnings)


class BriefingRun(BaseModel):
    """Operational metadata for a generation attempt."""

    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    idempotency_key: str
    status: SourceHealth
    started_at: datetime
    finished_at: datetime | None = None
    briefing_id: UUID | None = None
    warnings: list[BriefingWarning] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
