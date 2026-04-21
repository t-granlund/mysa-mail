"""Base Email Provider Interface.

Defines the abstract interface that all email providers must implement.
This allows Mysa Mail to work uniformly with different email services.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel


class ProviderType(StrEnum):
    """Supported email provider types."""
    MICROSOFT = "microsoft"
    GOOGLE = "google"
    APPLE = "apple"


@dataclass
class ProviderCapabilities:
    """
    Capabilities supported by a provider.
    
    Not all providers support all features.
    """
    # Core email operations
    can_read_emails: bool = True
    can_send_emails: bool = True
    can_create_drafts: bool = True
    can_delete_emails: bool = True
    can_move_emails: bool = True
    can_search: bool = True
    
    # Folders/labels
    can_create_folders: bool = True
    can_manage_labels: bool = True
    
    # Calendar
    has_calendar: bool = False
    can_read_calendar: bool = False
    can_write_calendar: bool = False
    
    # Contacts
    has_contacts: bool = False
    can_read_contacts: bool = False
    
    # Advanced
    supports_push_notifications: bool = False
    supports_delta_sync: bool = False
    supports_batch_operations: bool = False
    
    # Provider-specific
    max_attachment_size_mb: int = 25
    max_recipients: int = 500


@dataclass
class ProviderConfig:
    """
    Configuration for an email provider connection.
    """
    provider_type: ProviderType
    account_id: str  # Unique identifier for this account
    email_address: str
    display_name: str | None = None
    
    # OAuth tokens (for Microsoft/Google)
    access_token: str | None = None
    refresh_token: str | None = None
    token_expires_at: datetime | None = None
    
    # IMAP credentials (for Apple/generic)
    imap_host: str | None = None
    imap_port: int = 993
    smtp_host: str | None = None
    smtp_port: int = 587
    username: str | None = None
    password: str | None = None  # App-specific password
    
    # Provider-specific settings
    extra: dict[str, Any] = field(default_factory=dict)


# Unified email message model (provider-agnostic)
class UnifiedMessage(BaseModel):
    """Provider-agnostic email message model."""
    
    # Identity
    id: str
    provider_type: ProviderType
    provider_message_id: str  # Original ID from provider
    
    # Threading
    thread_id: str | None = None
    in_reply_to: str | None = None
    references: list[str] = []
    
    # Headers
    subject: str = ""
    from_email: str = ""
    from_name: str = ""
    to_recipients: list[dict[str, str]] = []  # [{email, name}]
    cc_recipients: list[dict[str, str]] = []
    bcc_recipients: list[dict[str, str]] = []
    
    # Dates
    received_at: datetime | None = None
    sent_at: datetime | None = None
    
    # Content
    body_text: str = ""
    body_html: str = ""
    body_preview: str = ""
    
    # Status
    is_read: bool = False
    is_flagged: bool = False
    is_draft: bool = False
    importance: str = "normal"
    
    # Organization
    folder_id: str | None = None
    folder_name: str | None = None
    labels: list[str] = []
    categories: list[str] = []
    
    # Attachments
    has_attachments: bool = False
    attachments: list[dict[str, Any]] = []
    
    # Provider-specific
    raw_data: dict[str, Any] = {}
    web_link: str | None = None


class UnifiedFolder(BaseModel):
    """Provider-agnostic folder/label model."""
    
    id: str
    name: str
    provider_type: ProviderType
    
    # Folder hierarchy
    parent_id: str | None = None
    full_path: str = ""
    
    # Type hints
    is_inbox: bool = False
    is_drafts: bool = False
    is_sent: bool = False
    is_trash: bool = False
    is_spam: bool = False
    is_archive: bool = False
    is_system: bool = False  # System folder, can't be deleted
    
    # Stats
    total_count: int = 0
    unread_count: int = 0


@runtime_checkable
class EmailProvider(Protocol):
    """
    Protocol defining the interface all email providers must implement.
    """
    
    @property
    def provider_type(self) -> ProviderType:
        """Get the provider type."""
        ...
    
    @property
    def capabilities(self) -> ProviderCapabilities:
        """Get provider capabilities."""
        ...
    
    @property
    def config(self) -> ProviderConfig:
        """Get provider configuration."""
        ...
    
    # =========================================================================
    # Authentication
    # =========================================================================
    
    async def authenticate(self) -> bool:
        """Authenticate with the provider."""
        ...
    
    async def refresh_auth(self) -> bool:
        """Refresh authentication tokens."""
        ...
    
    async def is_authenticated(self) -> bool:
        """Check if currently authenticated."""
        ...
    
    # =========================================================================
    # Messages
    # =========================================================================
    
    async def get_messages(
        self,
        folder_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
        include_body: bool = False,
    ) -> list[UnifiedMessage]:
        """Get messages from a folder."""
        ...
    
    async def get_message(
        self,
        message_id: str,
        include_body: bool = True,
    ) -> UnifiedMessage:
        """Get a single message by ID."""
        ...
    
    async def search_messages(
        self,
        query: str,
        limit: int = 50,
    ) -> list[UnifiedMessage]:
        """Search messages."""
        ...
    
    async def mark_read(
        self,
        message_id: str,
        is_read: bool = True,
    ) -> None:
        """Mark message as read/unread."""
        ...
    
    async def move_message(
        self,
        message_id: str,
        folder_id: str,
    ) -> str:
        """Move message to folder. Returns new message ID."""
        ...
    
    async def delete_message(
        self,
        message_id: str,
        permanent: bool = False,
    ) -> None:
        """Delete message (move to trash or permanent)."""
        ...
    
    # =========================================================================
    # Drafts
    # =========================================================================
    
    async def create_draft(
        self,
        subject: str,
        body: str,
        to_recipients: list[str],
        cc_recipients: list[str] | None = None,
        body_type: str = "html",
    ) -> UnifiedMessage:
        """Create a draft message."""
        ...
    
    async def update_draft(
        self,
        draft_id: str,
        subject: str | None = None,
        body: str | None = None,
        to_recipients: list[str] | None = None,
    ) -> UnifiedMessage:
        """Update a draft."""
        ...
    
    async def send_draft(
        self,
        draft_id: str,
    ) -> str:
        """Send a draft. Returns sent message ID."""
        ...
    
    # =========================================================================
    # Folders
    # =========================================================================
    
    async def get_folders(self) -> list[UnifiedFolder]:
        """Get all folders/labels."""
        ...
    
    async def create_folder(
        self,
        name: str,
        parent_id: str | None = None,
    ) -> UnifiedFolder:
        """Create a new folder."""
        ...
    
    # =========================================================================
    # Cleanup
    # =========================================================================
    
    async def close(self) -> None:
        """Close connections and cleanup."""
        ...


class BaseProvider(ABC):
    """
    Abstract base class for email providers.
    
    Provides common functionality and enforces the interface.
    """
    
    def __init__(self, config: ProviderConfig):
        self._config = config
        self._capabilities = ProviderCapabilities()
    
    @property
    def provider_type(self) -> ProviderType:
        return self._config.provider_type
    
    @property
    def capabilities(self) -> ProviderCapabilities:
        return self._capabilities
    
    @property
    def config(self) -> ProviderConfig:
        return self._config
    
    # Abstract methods that must be implemented
    @abstractmethod
    async def authenticate(self) -> bool:
        pass
    
    @abstractmethod
    async def refresh_auth(self) -> bool:
        pass
    
    @abstractmethod
    async def is_authenticated(self) -> bool:
        pass
    
    @abstractmethod
    async def get_messages(
        self,
        folder_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
        include_body: bool = False,
    ) -> list[UnifiedMessage]:
        pass
    
    @abstractmethod
    async def get_message(
        self,
        message_id: str,
        include_body: bool = True,
    ) -> UnifiedMessage:
        pass
    
    @abstractmethod
    async def search_messages(
        self,
        query: str,
        limit: int = 50,
    ) -> list[UnifiedMessage]:
        pass
    
    @abstractmethod
    async def mark_read(
        self,
        message_id: str,
        is_read: bool = True,
    ) -> None:
        pass
    
    @abstractmethod
    async def move_message(
        self,
        message_id: str,
        folder_id: str,
    ) -> str:
        pass
    
    @abstractmethod
    async def delete_message(
        self,
        message_id: str,
        permanent: bool = False,
    ) -> None:
        pass
    
    @abstractmethod
    async def create_draft(
        self,
        subject: str,
        body: str,
        to_recipients: list[str],
        cc_recipients: list[str] | None = None,
        body_type: str = "html",
    ) -> UnifiedMessage:
        pass
    
    @abstractmethod
    async def update_draft(
        self,
        draft_id: str,
        subject: str | None = None,
        body: str | None = None,
        to_recipients: list[str] | None = None,
    ) -> UnifiedMessage:
        pass
    
    @abstractmethod
    async def send_draft(
        self,
        draft_id: str,
    ) -> str:
        pass
    
    @abstractmethod
    async def get_folders(self) -> list[UnifiedFolder]:
        pass
    
    @abstractmethod
    async def create_folder(
        self,
        name: str,
        parent_id: str | None = None,
    ) -> UnifiedFolder:
        pass
    
    @abstractmethod
    async def close(self) -> None:
        pass
    
    # Context manager support
    async def __aenter__(self) -> "BaseProvider":
        await self.authenticate()
        return self
    
    async def __aexit__(self, *args: object) -> None:
        await self.close()
