"""Personal intelligence briefing subsystem.

This package is the Python-native absorption target for the old
News-Household Rust briefing generator. The migration is intentionally
adapter-assisted: the Rust implementation remains an oracle/fallback until
these contracts prove parity source-by-source.
"""

from mysa_mail.briefing.export import BriefingExportResult, StaticBriefingExporter, archive_filename
from mysa_mail.briefing.models import (
    Briefing,
    BriefingItem,
    BriefingPriority,
    BriefingRun,
    BriefingSection,
    BriefingSlot,
    BriefingSourceResult,
    BriefingWarning,
    SourceHealth,
)
from mysa_mail.briefing.parity import (
    ParityDiff,
    ParityReport,
    compare_briefings,
    normalize_briefing,
)
from mysa_mail.briefing.protocol import BriefingSource
from mysa_mail.briefing.renderer import BriefingHtmlRenderer, render_briefing_html
from mysa_mail.briefing.service import BriefingService
from mysa_mail.briefing.sources.calendar import BriefingCalendarEvent, CalendarBriefingSource
from mysa_mail.briefing.sources.email_intel import (
    EmailIntelBriefingSource,
    EmailIntelItem,
    EmailIntelKind,
)
from mysa_mail.briefing.sources.reminders import RemindersBriefingSource

__all__ = [
    "Briefing",
    "BriefingExportResult",
    "BriefingHtmlRenderer",
    "BriefingItem",
    "BriefingPriority",
    "BriefingRun",
    "BriefingSection",
    "BriefingSlot",
    "BriefingSource",
    "BriefingSourceResult",
    "BriefingService",
    "BriefingWarning",
    "BriefingCalendarEvent",
    "CalendarBriefingSource",
    "EmailIntelBriefingSource",
    "EmailIntelItem",
    "EmailIntelKind",
    "RemindersBriefingSource",
    "StaticBriefingExporter",
    "ParityDiff",
    "ParityReport",
    "SourceHealth",
    "archive_filename",
    "compare_briefings",
    "normalize_briefing",
    "render_briefing_html",
]
