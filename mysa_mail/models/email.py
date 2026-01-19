"""Email message models.

This module defines Pydantic models for representing email messages,
threads, and related data structures. These models are designed to
work with Microsoft Graph API responses while providing a clean
domain interface.

Example:
    >>> from mysa_mail.models.email import EmailMessage
    >>> email = EmailMessage(
    ...     id="AAMk...",
    ...     subject="Hello World",
    ...     from_address=EmailAddress(email="sender@example.com"),
    ...     received_at=datetime.now(UTC),
    ... )
"""

from datetime import UTC, datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EmailAddress(BaseModel):
    """Email address with optional display name.

    Attributes:
        email: The email address.
        name: Optional display name for the address.
    """

    model_config = ConfigDict(frozen=True)

    email: str = Field(..., description="Email address")
    name: str | None = Field(default=None, description="Display name")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        """Normalize email address to lowercase."""
        return v.lower().strip()

    @property
    def domain(self) -> str:
        """Extract domain from email address.

        Returns:
            Domain portion of the email address.
        """
        return self.email.split("@")[-1]

    @property
    def display(self) -> str:
        """Get formatted display string.

        Returns:
            Display name with email, or just email if no name.
        """
        if self.name:
            return f"{self.name} <{self.email}>"
        return self.email

    @classmethod
    def from_graph(cls, data: dict[str, str | dict[str, str]]) -> Self:
        """Create from Microsoft Graph API response.

        Args:
            data: Graph API emailAddress object.

        Returns:
            EmailAddress instance.
        """
        email_address = data.get("emailAddress", {})
        if isinstance(email_address, dict):
            return cls(
                email=str(email_address.get("address", "")),
                name=email_address.get("name"),
            )
        return cls(email=str(email_address))


class EmailMessage(BaseModel):
    """Email message model representing a single email.

    This model captures the essential properties of an email message
    for classification and processing purposes.

    Attributes:
        id: Microsoft Graph message ID.
        conversation_id: Conversation/thread ID for grouping.
        subject: Email subject line.
        from_address: Sender email address.
        to_addresses: List of recipient addresses.
        cc_addresses: List of CC recipient addresses.
        received_at: When the email was received.
        sent_at: When the email was sent.
        body_preview: First ~255 characters of body text.
        body_content: Full body content (HTML or text).
        body_type: Content type ('html' or 'text').
        importance: Email importance level.
        has_attachments: Whether email has attachments.
        is_read: Whether email has been read.
        is_draft: Whether email is a draft.
        internet_message_id: RFC 2822 Message-ID header.
        categories: Microsoft 365 categories applied.
        web_link: Link to view email in Outlook web.
    """

    model_config = ConfigDict(frozen=True)

    # Identity
    id: str = Field(..., description="Microsoft Graph message ID")
    conversation_id: str | None = Field(default=None, description="Conversation thread ID")
    internet_message_id: str | None = Field(default=None, description="RFC 2822 Message-ID")

    # Content
    subject: str = Field(default="", description="Email subject line")
    body_preview: str = Field(default="", description="Body preview text")
    body_content: str | None = Field(default=None, description="Full body content")
    body_type: str = Field(default="text", description="Body content type (html/text)")

    # Addresses
    from_address: EmailAddress | None = Field(default=None, description="Sender address")
    to_addresses: list[EmailAddress] = Field(default_factory=list, description="Recipients")
    cc_addresses: list[EmailAddress] = Field(default_factory=list, description="CC recipients")

    # Timestamps
    received_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="When email was received",
    )
    sent_at: datetime | None = Field(default=None, description="When email was sent")

    # Metadata
    importance: str = Field(default="normal", description="Importance level")
    has_attachments: bool = Field(default=False, description="Has attachments")
    is_read: bool = Field(default=False, description="Has been read")
    is_draft: bool = Field(default=False, description="Is a draft")
    categories: list[str] = Field(default_factory=list, description="Applied categories")
    web_link: str | None = Field(default=None, description="Outlook web link")
    
    # Mailing List Headers
    list_unsubscribe: str | None = Field(
        default=None,
        description="List-Unsubscribe header (URL or mailto)",
    )
    list_id: str | None = Field(
        default=None,
        description="List-ID header for mailing list identification",
    )
    x_mailer: str | None = Field(
        default=None,
        description="X-Mailer header identifying sending software",
    )
    
    # Thread Tracking
    in_reply_to: str | None = Field(
        default=None,
        description="In-Reply-To header for thread tracking",
    )
    references: list[str] = Field(
        default_factory=list,
        description="References header (list of message IDs in thread)",
    )
    
    # Extended Headers (for advanced classification)
    x_priority: int | None = Field(
        default=None,
        description="X-Priority header (1=high, 3=normal, 5=low)",
    )
    precedence: str | None = Field(
        default=None,
        description="Precedence header (bulk, list, junk)",
    )
    auto_submitted: str | None = Field(
        default=None,
        description="Auto-Submitted header for automated messages",
    )

    @property
    def sender_domain(self) -> str | None:
        """Get the sender's email domain.

        Returns:
            Domain string or None if no sender.
        """
        if self.from_address:
            return self.from_address.domain
        return None

    @property
    def all_recipients(self) -> list[EmailAddress]:
        """Get all recipients (to + cc).

        Returns:
            Combined list of all recipient addresses.
        """
        return self.to_addresses + self.cc_addresses

    @property
    def age_hours(self) -> float:
        """Get email age in hours.

        Returns:
            Hours since email was received.
        """
        delta = datetime.now(UTC) - self.received_at.replace(tzinfo=UTC)
        return delta.total_seconds() / 3600

    @property
    def is_urgent(self) -> bool:
        """Check if email is marked as high importance.

        Returns:
            True if importance is 'high'.
        """
        return self.importance.lower() == "high"
    
    @property
    def is_mailing_list(self) -> bool:
        """Check if email is from a mailing list.
        
        Detects mailing list based on standard headers.

        Returns:
            True if list-unsubscribe or list-id headers present.
        """
        return bool(self.list_unsubscribe or self.list_id)
    
    @property
    def is_automated(self) -> bool:
        """Check if email appears to be automated.
        
        Returns:
            True if auto-submitted header or noreply sender.
        """
        if self.auto_submitted and self.auto_submitted.lower() != "no":
            return True
        if self.precedence and self.precedence.lower() in ("bulk", "list", "junk"):
            return True
        if self.from_address:
            sender = self.from_address.email.lower()
            if any(x in sender for x in ["noreply", "no-reply", "donotreply"]):
                return True
        return False
    
    @property
    def is_high_priority(self) -> bool:
        """Check if email has high priority indicators.
        
        Returns:
            True if importance is high or x-priority indicates high.
        """
        if self.importance.lower() == "high":
            return True
        if self.x_priority and self.x_priority <= 2:
            return True
        return False
    
    @property
    def has_unsubscribe(self) -> bool:
        """Check if email has unsubscribe option.
        
        Returns:
            True if List-Unsubscribe header present.
        """
        return bool(self.list_unsubscribe)
    
    @property  
    def unsubscribe_url(self) -> str | None:
        """Extract HTTP unsubscribe URL if present.
        
        Returns:
            URL string or None.
        """
        if not self.list_unsubscribe:
            return None
        # List-Unsubscribe can contain <url>, <mailto:...>
        import re
        urls = re.findall(r'<(https?://[^>]+)>', self.list_unsubscribe)
        return urls[0] if urls else None
    
    @property
    def unsubscribe_mailto(self) -> str | None:
        """Extract mailto unsubscribe address if present.
        
        Returns:
            Mailto address or None.
        """
        if not self.list_unsubscribe:
            return None
        import re
        mailtos = re.findall(r'<(mailto:[^>]+)>', self.list_unsubscribe)
        return mailtos[0] if mailtos else None

    @classmethod
    def from_graph(cls, data: dict[str, object]) -> Self:
        """Create from Microsoft Graph API response.

        Args:
            data: Graph API message object.

        Returns:
            EmailMessage instance.
        """
        # Parse addresses
        from_data = data.get("from")
        from_address = EmailAddress.from_graph(from_data) if from_data else None  # type: ignore[arg-type]

        to_data = data.get("toRecipients", [])
        to_addresses = [EmailAddress.from_graph(r) for r in to_data]  # type: ignore[union-attr, arg-type]

        cc_data = data.get("ccRecipients", [])
        cc_addresses = [EmailAddress.from_graph(r) for r in cc_data]  # type: ignore[union-attr, arg-type]

        # Parse body
        body = data.get("body", {})
        body_content = body.get("content") if isinstance(body, dict) else None  # type: ignore[union-attr]
        body_type = body.get("contentType", "text") if isinstance(body, dict) else "text"  # type: ignore[union-attr]

        # Parse timestamps
        received_str = data.get("receivedDateTime")
        received_at = (
            datetime.fromisoformat(str(received_str).replace("Z", "+00:00"))
            if received_str
            else datetime.now(UTC)
        )

        sent_str = data.get("sentDateTime")
        sent_at = (
            datetime.fromisoformat(str(sent_str).replace("Z", "+00:00"))
            if sent_str
            else None
        )

        # Parse internet headers if available
        internet_headers = data.get("internetMessageHeaders", [])
        headers_dict: dict[str, str] = {}
        if isinstance(internet_headers, list):
            for header in internet_headers:
                if isinstance(header, dict):
                    name = str(header.get("name", "")).lower()
                    value = str(header.get("value", ""))
                    headers_dict[name] = value
        
        # Extract mailing list headers
        list_unsubscribe = headers_dict.get("list-unsubscribe")
        list_id = headers_dict.get("list-id")
        x_mailer = headers_dict.get("x-mailer")
        in_reply_to = headers_dict.get("in-reply-to")
        precedence = headers_dict.get("precedence")
        auto_submitted = headers_dict.get("auto-submitted")
        
        # Parse references (space-separated message IDs)
        references_str = headers_dict.get("references", "")
        references = [r.strip() for r in references_str.split() if r.strip()]
        
        # Parse X-Priority
        x_priority_str = headers_dict.get("x-priority", "")
        x_priority = None
        if x_priority_str:
            try:
                x_priority = int(x_priority_str.split()[0])
            except (ValueError, IndexError):
                pass
        
        return cls(
            id=str(data.get("id", "")),
            conversation_id=data.get("conversationId"),  # type: ignore[arg-type]
            internet_message_id=data.get("internetMessageId"),  # type: ignore[arg-type]
            subject=str(data.get("subject", "")),
            body_preview=str(data.get("bodyPreview", "")),
            body_content=body_content,  # type: ignore[arg-type]
            body_type=str(body_type),
            from_address=from_address,
            to_addresses=to_addresses,
            cc_addresses=cc_addresses,
            received_at=received_at,
            sent_at=sent_at,
            importance=str(data.get("importance", "normal")),
            has_attachments=bool(data.get("hasAttachments", False)),
            is_read=bool(data.get("isRead", False)),
            is_draft=bool(data.get("isDraft", False)),
            categories=list(data.get("categories", [])),  # type: ignore[arg-type]
            web_link=data.get("webLink"),  # type: ignore[arg-type]
            # Mailing list headers
            list_unsubscribe=list_unsubscribe,
            list_id=list_id,
            x_mailer=x_mailer,
            # Thread tracking
            in_reply_to=in_reply_to,
            references=references,
            # Extended headers
            x_priority=x_priority,
            precedence=precedence,
            auto_submitted=auto_submitted,
        )


class EmailThread(BaseModel):
    """Email conversation thread model.

    Groups related messages by conversation ID for thread-aware
    classification and processing.

    Attributes:
        conversation_id: Unique identifier for the thread.
        subject: Thread subject (from first message).
        messages: List of messages in the thread.
        participant_domains: Set of unique domains in thread.
    """

    model_config = ConfigDict(frozen=True)

    conversation_id: str = Field(..., description="Conversation thread ID")
    subject: str = Field(default="", description="Thread subject")
    messages: list[EmailMessage] = Field(default_factory=list, description="Thread messages")

    @property
    def message_count(self) -> int:
        """Get number of messages in thread.

        Returns:
            Count of messages.
        """
        return len(self.messages)

    @property
    def participant_domains(self) -> set[str]:
        """Get unique participant domains in thread.

        Returns:
            Set of domain strings.
        """
        domains: set[str] = set()
        for msg in self.messages:
            if msg.sender_domain:
                domains.add(msg.sender_domain)
            for recipient in msg.all_recipients:
                domains.add(recipient.domain)
        return domains

    @property
    def latest_message(self) -> EmailMessage | None:
        """Get the most recent message in thread.

        Returns:
            Most recent EmailMessage or None if empty.
        """
        if not self.messages:
            return None
        return max(self.messages, key=lambda m: m.received_at)

    @property
    def is_unread(self) -> bool:
        """Check if thread has any unread messages.

        Returns:
            True if any message is unread.
        """
        return any(not msg.is_read for msg in self.messages)
