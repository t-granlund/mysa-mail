"""Signal detection modules for email classification.

This package contains individual signal detectors that analyze
different aspects of emails to contribute to classification decisions.

Each signal module exports a Signal-compatible class that can be
used by the orchestrator.
"""

from mysa_mail.classifiers.signals.actionability import ActionabilitySignal
from mysa_mail.classifiers.signals.automation import AutomationSignal
from mysa_mail.classifiers.signals.domain import DomainSignal
from mysa_mail.classifiers.signals.receipt import ReceiptSignal
from mysa_mail.classifiers.signals.subscription import SubscriptionSignal

from typing import Protocol, runtime_checkable
from mysa_mail.models.email import EmailMessage
from mysa_mail.models.classification import SignalMatch


@runtime_checkable
class Signal(Protocol):
    """Protocol for signal detectors.

    All signal detectors must implement this interface to be used
    by the classification orchestrator.
    """

    @property
    def name(self) -> str:
        """Get the signal name."""
        ...

    async def detect(self, message: EmailMessage) -> list[SignalMatch]:
        """Detect signals in an email message.

        Args:
            message: Email message to analyze.

        Returns:
            List of signal matches found.
        """
        ...


__all__ = [
    "Signal",
    "DomainSignal",
    "AutomationSignal",
    "SubscriptionSignal",
    "ActionabilitySignal",
    "ReceiptSignal",
]
