"""Data models for Mysa Mail.

This package contains all Pydantic models used for data validation,
serialization, and domain representation.

Modules:
    bucket: Storage and action bucket enums
    classification: Classification result models
    email: Email message and address models
    group: Microsoft 365 Groups models
    rule: Rule definition models
    subscription: Subscription card models
"""

from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.classification import (
    ClassificationResult,
    SignalMatch,
    ReasonCode,
)
from mysa_mail.models.email import EmailAddress, EmailMessage, EmailThread
from mysa_mail.models.group import (
    M365Group,
    GroupConversation,
    GroupThread,
    GroupPost,
    SearchResult,
)
from mysa_mail.models.rule import Rule, RuleCondition, RuleSet
from mysa_mail.models.subscription import (
    SubscriptionCard,
    SubscriptionFrequency,
    SubscriptionStatus,
    SubscriptionSummary,
    SuggestedAction,
)

__all__ = [
    # Buckets
    "ActionBucket",
    "StorageBucket",
    # Classification
    "ClassificationResult",
    "SignalMatch",
    "ReasonCode",
    # Email
    "EmailAddress",
    "EmailMessage",
    "EmailThread",
    # Groups
    "M365Group",
    "GroupConversation",
    "GroupThread",
    "GroupPost",
    "SearchResult",
    # Rules
    "Rule",
    "RuleCondition",
    "RuleSet",
    # Subscriptions
    "SubscriptionCard",
    "SubscriptionFrequency",
    "SubscriptionStatus",
    "SubscriptionSummary",
    "SuggestedAction",
]
