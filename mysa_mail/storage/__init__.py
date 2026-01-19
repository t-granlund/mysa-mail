"""Storage layer for Mysa Mail.

This package provides database models, session management, and
persistent analytics tracking.

Modules:
    database: SQLAlchemy async models and session management
    inbox_index: Persistent inbox analytics and sender tracking
"""

from mysa_mail.storage.database import (
    Base,
    InboxIndex,
    RuleDB,
    SubscriptionCardDB,
    PendingApprovalDB,
    AuditLog,
    get_session,
    init_db,
)
from mysa_mail.storage.inbox_index import (
    InboxIndexService,
    SenderStats,
    DomainStats,
    ThreadInfo,
    ThreadState,
    SenderType,
    InboxAnalytics,
)

__all__ = [
    # Database
    "Base",
    "InboxIndex",
    "RuleDB",
    "SubscriptionCardDB",
    "PendingApprovalDB",
    "AuditLog",
    "get_session",
    "init_db",
    # Inbox Index Service
    "InboxIndexService",
    "SenderStats",
    "DomainStats",
    "ThreadInfo",
    "ThreadState",
    "SenderType",
    "InboxAnalytics",
]
