"""API routes for Mysa Mail.

This package contains all FastAPI route handlers organized by domain.

Modules:
    brief: Daily brief endpoints
    groups: M365 Groups endpoints
    messages: Email message CRUD endpoints
    rules: Rule management endpoints
    search: Search endpoints
    subscriptions: Subscription management endpoints
    triage: Triage queue endpoints
"""

from mysa_mail.api.routes import (
    brief,
    groups,
    messages,
    rules,
    search,
    subscriptions,
    triage,
)

__all__ = [
    "brief",
    "groups",
    "messages",
    "rules",
    "search",
    "subscriptions",
    "triage",
]
