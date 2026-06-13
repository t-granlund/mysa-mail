"""Email Provider Abstraction Layer.

Provides a unified interface for email providers:
- Google Gmail (via Gmail API)
- Apple iCloud (via IMAP)

The abstraction allows Mysa Mail to work with any email provider
through a consistent API, enabling multi-account support.
"""

from mysa_mail.providers.base import (
    EmailProvider,
    ProviderType,
    ProviderConfig,
    ProviderCapabilities,
)
from mysa_mail.providers.google import GoogleProvider
from mysa_mail.providers.apple import AppleProvider
from mysa_mail.providers.manager import (
    ProviderManager,
    get_provider_manager,
)

__all__ = [
    # Base
    "EmailProvider",
    "ProviderType",
    "ProviderConfig",
    "ProviderCapabilities",
    # Providers
    "GoogleProvider",
    "AppleProvider",
    # Manager
    "ProviderManager",
    "get_provider_manager",
]
