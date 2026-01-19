"""Email classification system.

This package contains the classification orchestrator and individual
signal detectors for categorizing emails.

Modules:
    orchestrator: Main classification coordinator
    signals/: Individual signal detection modules
"""

from mysa_mail.classifiers.orchestrator import ClassificationOrchestrator
from mysa_mail.classifiers.signals import (
    ActionabilitySignal,
    AutomationSignal,
    DomainSignal,
    ReceiptSignal,
    Signal,
    SubscriptionSignal,
)

__all__ = [
    "ClassificationOrchestrator",
    "Signal",
    "DomainSignal",
    "AutomationSignal",
    "SubscriptionSignal",
    "ActionabilitySignal",
    "ReceiptSignal",
]
