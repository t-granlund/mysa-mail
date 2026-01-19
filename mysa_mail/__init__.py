"""Mysa Mail - Microsoft 365 Email Operations Agent.

An intelligent email triage and classification system for Microsoft 365
mailboxes, featuring signal-based classification, subscription management,
and approval workflows.

Example:
    >>> from mysa_mail.services import GraphClient, get_auth_service
    >>> from mysa_mail.classifiers import ClassificationOrchestrator
    >>> 
    >>> auth = get_auth_service()
    >>> orchestrator = ClassificationOrchestrator()
    >>> 
    >>> async with GraphClient(auth) as graph:
    ...     messages = await graph.get_unread_messages(limit=10)
    ...     for msg in messages:
    ...         result = await orchestrator.classify(msg)
    ...         print(f"{msg.subject}: {result.storage_bucket}")

CLI Usage:
    $ mysa-mail auth login
    $ mysa-mail brief
    $ mysa-mail serve
    $ mysa-mail classify inbox
"""

__version__ = "0.1.0"
__author__ = "Mysa Mail Team"
__email__ = "support@mysamail.dev"

# Core exports
from mysa_mail.config import Settings, get_settings
from mysa_mail.classifiers.orchestrator import ClassificationOrchestrator
from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.email import EmailMessage
from mysa_mail.models.classification import ClassificationResult

__all__ = [
    # Metadata
    "__version__",
    "__author__",
    "__email__",
    # Configuration
    "Settings",
    "get_settings",
    # Core Classes
    "ClassificationOrchestrator",
    # Models
    "ActionBucket",
    "StorageBucket",
    "EmailMessage",
    "ClassificationResult",
]
