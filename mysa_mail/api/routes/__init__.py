"""API routes for Mysa Mail.

This package contains all FastAPI route handlers organized by domain.

Modules:
    accounts: Multi-account management endpoints
    ai: AI-powered features (smart replies, summarization)
    brief: Daily brief endpoints
    drafts: Draft composition and send endpoints
    groups: M365 Groups endpoints
    messages: Email message CRUD endpoints
    rules: Rule management endpoints
    search: Search endpoints
    subscriptions: Subscription management endpoints
    triage: Triage queue endpoints
"""

from mysa_mail.api.routes import (
    accounts,
    ai,
    brief,
    briefing,
    drafts,
    groups,
    messages,
    rules,
    search,
    subscriptions,
    triage,
)

__all__ = [
    "accounts",
    "ai",
    "brief",
    "briefing",
    "drafts",
    "groups",
    "messages",
    "rules",
    "search",
    "subscriptions",
    "triage",
]
