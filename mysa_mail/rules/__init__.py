"""Rule engine for email classification.

This package provides the rule matching engine and change set management
for custom email routing and classification.

Modules:
    engine: Rule matching and evaluation
    change_set: Change set management for batch operations
"""

from mysa_mail.rules.change_set import ChangeSet, ChangeSetItem, ChangeType
from mysa_mail.rules.engine import RuleEngine

__all__ = [
    "RuleEngine",
    "ChangeSet",
    "ChangeSetItem",
    "ChangeType",
]
