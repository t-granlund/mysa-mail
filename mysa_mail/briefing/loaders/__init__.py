"""Briefing source loader adapters."""

from mysa_mail.briefing.loaders.calendar_caldav import CalDAVCalendarLoader
from mysa_mail.briefing.loaders.email_graph import GraphEmailIntelLoader

__all__ = ["CalDAVCalendarLoader", "GraphEmailIntelLoader"]
