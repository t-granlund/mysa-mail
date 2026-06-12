"""Apple iCloud Email & Calendar Provider.

Provides access to iCloud services:
- Email: IMAP/SMTP (only option - Apple has no email REST API)
- Calendar: CalDAV (full-featured open standard)
- Contacts: CardDAV (for future use)

Requires an app-specific password for authentication:
https://support.apple.com/en-us/HT204397

CalDAV/CardDAV endpoints:
- Calendar: https://caldav.icloud.com
- Contacts: https://contacts.icloud.com
"""

import asyncio
import email
from datetime import datetime, UTC
from email.header import decode_header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import imaplib
import smtplib
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from mysa_mail.services.caldav_client import CalDAVClient

from mysa_mail.providers.base import (
    BaseProvider,
    ProviderType,
    ProviderConfig,
    ProviderCapabilities,
    UnifiedMessage,
    UnifiedFolder,
)
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

# iCloud IMAP/SMTP settings
ICLOUD_IMAP_HOST = "imap.mail.me.com"
ICLOUD_IMAP_PORT = 993
ICLOUD_SMTP_HOST = "smtp.mail.me.com"
ICLOUD_SMTP_PORT = 587

# iCloud CalDAV settings
ICLOUD_CALDAV_HOST = "caldav.icloud.com"
ICLOUD_CALDAV_URL = "https://caldav.icloud.com"
ICLOUD_CARDDAV_HOST = "contacts.icloud.com"


class AppleProvider(BaseProvider):
    """
    Apple iCloud email provider using IMAP/SMTP.
    
    Requires an app-specific password for authentication:
    https://support.apple.com/en-us/HT204397
    """
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        
        # Set iCloud-specific defaults
        config.imap_host = config.imap_host or ICLOUD_IMAP_HOST
        config.imap_port = config.imap_port or ICLOUD_IMAP_PORT
        config.smtp_host = config.smtp_host or ICLOUD_SMTP_HOST
        config.smtp_port = config.smtp_port or ICLOUD_SMTP_PORT
        
        # iCloud capabilities (IMAP + CalDAV)
        self._capabilities = ProviderCapabilities(
            can_read_emails=True,
            can_send_emails=True,
            can_create_drafts=True,
            can_delete_emails=True,
            can_move_emails=True,
            can_search=True,
            can_create_folders=True,
            can_manage_labels=False,  # IMAP doesn't have labels
            has_calendar=True,  # CalDAV supported
            can_read_calendar=True,
            can_write_calendar=True,
            supports_push_notifications=False,  # IMAP IDLE is limited
            supports_delta_sync=False,
            supports_batch_operations=False,
            max_attachment_size_mb=20,
            max_recipients=100,
        )
        
        self._imap: imaplib.IMAP4_SSL | None = None
        self._caldav: "CalDAVClient | None" = None
        self._authenticated = False
    
    def _get_imap(self) -> imaplib.IMAP4_SSL:
        """Get or create IMAP connection."""
        if self._imap is None:
            self._imap = imaplib.IMAP4_SSL(
                self._config.imap_host or ICLOUD_IMAP_HOST,
                self._config.imap_port or ICLOUD_IMAP_PORT,
            )
        return self._imap
    
    def _decode_header_value(self, value: str | None) -> str:
        """Decode email header value."""
        if not value:
            return ""
        
        decoded_parts = decode_header(value)
        result = []
        for content, encoding in decoded_parts:
            if isinstance(content, bytes):
                result.append(content.decode(encoding or "utf-8", errors="ignore"))
            else:
                result.append(content)
        return "".join(result)
    
    def _parse_address(self, addr: str) -> tuple[str, str]:
        """Parse email address into (name, email)."""
        if "<" in addr:
            parts = addr.split("<")
            name = parts[0].strip().strip('"')
            email_addr = parts[1].rstrip(">")
        else:
            name = ""
            email_addr = addr.strip()
        return name, email_addr
    
    def _parse_message(
        self,
        msg_id: str,
        msg_bytes: bytes,
        folder: str = "INBOX",
    ) -> UnifiedMessage:
        """Parse raw email to unified format."""
        msg = email.message_from_bytes(msg_bytes)
        
        # Parse headers
        subject = self._decode_header_value(msg.get("Subject"))
        from_header = self._decode_header_value(msg.get("From", ""))
        from_name, from_email = self._parse_address(from_header)
        
        # Parse recipients
        def parse_recipients(header: str) -> list[dict[str, str]]:
            value = self._decode_header_value(msg.get(header, ""))
            if not value:
                return []
            recipients = []
            for addr in value.split(","):
                name, email_addr = self._parse_address(addr)
                recipients.append({"email": email_addr, "name": name})
            return recipients
        
        to_recipients = parse_recipients("To")
        cc_recipients = parse_recipients("Cc")
        
        # Parse date
        date_str = msg.get("Date", "")
        received_at = None
        if date_str:
            try:
                # Try to parse the date
                from email.utils import parsedate_to_datetime
                received_at = parsedate_to_datetime(date_str)
            except Exception:
                pass
        
        # Extract body
        body_text = ""
        body_html = ""
        
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == "text/plain" and not body_text:
                    body_text = part.get_payload(decode=True).decode("utf-8", errors="ignore")
                elif content_type == "text/html" and not body_html:
                    body_html = part.get_payload(decode=True).decode("utf-8", errors="ignore")
        else:
            content_type = msg.get_content_type()
            payload = msg.get_payload(decode=True)
            if payload:
                decoded = payload.decode("utf-8", errors="ignore")
                if content_type == "text/html":
                    body_html = decoded
                else:
                    body_text = decoded
        
        # Check for attachments
        has_attachments = False
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_disposition() == "attachment":
                    has_attachments = True
                    break
        
        # Generate preview
        preview = body_text[:200] if body_text else ""
        
        return UnifiedMessage(
            id=f"apple:{msg_id}",
            provider_type=ProviderType.APPLE,
            provider_message_id=msg_id,
            thread_id=msg.get("Message-ID"),
            in_reply_to=msg.get("In-Reply-To"),
            subject=subject,
            from_email=from_email,
            from_name=from_name,
            to_recipients=to_recipients,
            cc_recipients=cc_recipients,
            received_at=received_at,
            body_text=body_text,
            body_html=body_html,
            body_preview=preview,
            is_read=True,  # IMAP can't easily tell
            folder_id=folder,
            folder_name=folder,
            has_attachments=has_attachments,
        )
    
    # =========================================================================
    # Authentication
    # =========================================================================
    
    async def authenticate(self) -> bool:
        """Authenticate with iCloud IMAP."""
        try:
            imap = self._get_imap()
            
            # Login with app-specific password
            username = self._config.username or self._config.email_address
            password = self._config.password
            
            if not username or not password:
                logger.error("Missing iCloud credentials")
                return False
            
            # IMAP operations are blocking, run in thread pool
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, imap.login, username, password)
            
            self._authenticated = True
            
            # Initialize CalDAV client for calendar
            from mysa_mail.services.caldav_client import CalDAVClient
            self._caldav = CalDAVClient(
                username=username,
                password=password,
                base_url=ICLOUD_CALDAV_URL,
            )
            
            logger.info("Authenticated with iCloud", email=self._config.email_address)
            return True
            
        except Exception as e:
            logger.error("iCloud authentication failed", error=str(e))
            return False
    
    async def refresh_auth(self) -> bool:
        """Reconnect to IMAP."""
        # Close existing connection
        if self._imap:
            try:
                self._imap.logout()
            except Exception:
                pass
            self._imap = None
        
        # Reconnect
        return await self.authenticate()
    
    async def is_authenticated(self) -> bool:
        """Check if authenticated."""
        return self._authenticated
    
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
        """Get messages from IMAP folder."""
        if not self._authenticated:
            await self.authenticate()
        
        imap = self._get_imap()
        folder = folder_id or "INBOX"
        
        loop = asyncio.get_event_loop()
        
        # Select folder
        await loop.run_in_executor(None, imap.select, folder)
        
        # Search for all messages
        _, data = await loop.run_in_executor(
            None,
            lambda: imap.search(None, "ALL")
        )
        
        message_ids = data[0].split()
        # Get latest messages first
        message_ids = list(reversed(message_ids))
        # Apply pagination
        message_ids = message_ids[offset:offset + limit]
        
        messages = []
        for msg_id in message_ids:
            fetch_parts = "(RFC822)" if include_body else "(RFC822.HEADER)"
            _, msg_data = await loop.run_in_executor(
                None,
                lambda mid=msg_id: imap.fetch(mid, fetch_parts)
            )
            
            if msg_data[0]:
                raw_email = msg_data[0][1]
                messages.append(self._parse_message(
                    msg_id.decode(),
                    raw_email,
                    folder,
                ))
        
        return messages
    
    async def get_message(
        self,
        message_id: str,
        include_body: bool = True,
    ) -> UnifiedMessage:
        """Get a single message."""
        if message_id.startswith("apple:"):
            message_id = message_id[6:]
        
        if not self._authenticated:
            await self.authenticate()
        
        imap = self._get_imap()
        loop = asyncio.get_event_loop()
        
        _, data = await loop.run_in_executor(
            None,
            lambda: imap.fetch(message_id.encode(), "(RFC822)")
        )
        
        if data[0]:
            return self._parse_message(message_id, data[0][1])
        
        raise ValueError(f"Message not found: {message_id}")
    
    async def search_messages(
        self,
        query: str,
        limit: int = 50,
    ) -> list[UnifiedMessage]:
        """Search messages using IMAP search."""
        if not self._authenticated:
            await self.authenticate()
        
        imap = self._get_imap()
        loop = asyncio.get_event_loop()
        
        await loop.run_in_executor(None, imap.select, "INBOX")
        
        # IMAP search - search in subject and from
        _, data = await loop.run_in_executor(
            None,
            lambda: imap.search(None, f'(OR SUBJECT "{query}" FROM "{query}")')
        )
        
        message_ids = data[0].split()[:limit]
        
        messages = []
        for msg_id in reversed(message_ids):
            _, msg_data = await loop.run_in_executor(
                None,
                lambda mid=msg_id: imap.fetch(mid, "(RFC822.HEADER)")
            )
            
            if msg_data[0]:
                messages.append(self._parse_message(
                    msg_id.decode(),
                    msg_data[0][1],
                ))
        
        return messages
    
    async def mark_read(
        self,
        message_id: str,
        is_read: bool = True,
    ) -> None:
        """Mark message as read/unread."""
        if message_id.startswith("apple:"):
            message_id = message_id[6:]
        
        if not self._authenticated:
            await self.authenticate()
        
        imap = self._get_imap()
        loop = asyncio.get_event_loop()
        
        if is_read:
            await loop.run_in_executor(
                None,
                lambda: imap.store(message_id.encode(), "+FLAGS", "\\Seen")
            )
        else:
            await loop.run_in_executor(
                None,
                lambda: imap.store(message_id.encode(), "-FLAGS", "\\Seen")
            )
    
    async def move_message(
        self,
        message_id: str,
        folder_id: str,
    ) -> str:
        """Move message to folder."""
        if message_id.startswith("apple:"):
            message_id = message_id[6:]
        
        if not self._authenticated:
            await self.authenticate()
        
        imap = self._get_imap()
        loop = asyncio.get_event_loop()
        
        # IMAP move = copy + delete
        await loop.run_in_executor(
            None,
            lambda: imap.copy(message_id.encode(), folder_id)
        )
        await loop.run_in_executor(
            None,
            lambda: imap.store(message_id.encode(), "+FLAGS", "\\Deleted")
        )
        await loop.run_in_executor(None, imap.expunge)
        
        # Return same ID (actual new ID unknown)
        return f"apple:{message_id}"
    
    async def delete_message(
        self,
        message_id: str,
        permanent: bool = False,
    ) -> None:
        """Delete message."""
        if message_id.startswith("apple:"):
            message_id = message_id[6:]
        
        if not self._authenticated:
            await self.authenticate()
        
        imap = self._get_imap()
        loop = asyncio.get_event_loop()
        
        if permanent:
            await loop.run_in_executor(
                None,
                lambda: imap.store(message_id.encode(), "+FLAGS", "\\Deleted")
            )
            await loop.run_in_executor(None, imap.expunge)
        else:
            # Move to Trash
            await self.move_message(f"apple:{message_id}", "Trash")
    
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
        """Create a draft."""
        if not self._authenticated:
            await self.authenticate()
        
        # Create email message
        if body_type == "html":
            msg = MIMEMultipart("alternative")
            msg.attach(MIMEText(body, "html"))
        else:
            msg = MIMEText(body, "plain")
        
        msg["Subject"] = subject
        msg["From"] = self._config.email_address
        msg["To"] = ", ".join(to_recipients)
        if cc_recipients:
            msg["Cc"] = ", ".join(cc_recipients)
        
        # Save to Drafts folder
        imap = self._get_imap()
        loop = asyncio.get_event_loop()
        
        await loop.run_in_executor(
            None,
            lambda: imap.append("Drafts", "\\Draft", None, msg.as_bytes())
        )
        
        # Return a representation (we don't have the exact ID)
        return UnifiedMessage(
            id="apple:draft",
            provider_type=ProviderType.APPLE,
            provider_message_id="draft",
            subject=subject,
            from_email=self._config.email_address,
            to_recipients=[{"email": e, "name": ""} for e in to_recipients],
            body_html=body if body_type == "html" else "",
            body_text=body if body_type == "text" else "",
            is_draft=True,
        )
    
    async def update_draft(
        self,
        draft_id: str,
        subject: str | None = None,
        body: str | None = None,
        to_recipients: list[str] | None = None,
    ) -> UnifiedMessage:
        """Update a draft (recreate it)."""
        # IMAP doesn't support editing, so we create a new draft
        # and the old one would need to be deleted
        if to_recipients is None:
            to_recipients = []
        if subject is None:
            subject = "(No subject)"
        if body is None:
            body = ""
        
        return await self.create_draft(subject, body, to_recipients)
    
    async def send_draft(
        self,
        draft_id: str,
    ) -> str:
        """Send a draft via SMTP."""
        # Fetch the draft first
        if draft_id.startswith("apple:"):
            draft_id = draft_id[6:]
        
        msg = await self.get_message(f"apple:{draft_id}", include_body=True)
        
        # Send via SMTP
        loop = asyncio.get_event_loop()
        
        def send_email() -> None:
            with smtplib.SMTP(self._config.smtp_host, self._config.smtp_port) as smtp:
                smtp.starttls()
                smtp.login(
                    self._config.username or self._config.email_address,
                    self._config.password,
                )
                
                email_msg = MIMEText(msg.body_html or msg.body_text, "html" if msg.body_html else "plain")
                email_msg["Subject"] = msg.subject
                email_msg["From"] = self._config.email_address
                email_msg["To"] = ", ".join([r["email"] for r in msg.to_recipients])
                
                smtp.send_message(email_msg)
        
        await loop.run_in_executor(None, send_email)
        
        # Delete the draft
        await self.delete_message(f"apple:{draft_id}", permanent=True)
        
        return draft_id
    
    # =========================================================================
    # Folders
    # =========================================================================
    
    async def get_folders(self) -> list[UnifiedFolder]:
        """Get all IMAP folders."""
        if not self._authenticated:
            await self.authenticate()
        
        imap = self._get_imap()
        loop = asyncio.get_event_loop()
        
        _, folders_data = await loop.run_in_executor(
            None,
            lambda: imap.list()
        )
        
        folders = []
        for folder_info in folders_data:
            if not folder_info:
                continue
            
            # Parse folder info like: b'(\\HasNoChildren) "/" "INBOX"'
            try:
                info_str = folder_info.decode()
                # Extract folder name (last quoted string)
                parts = info_str.split('"')
                if len(parts) >= 2:
                    name = parts[-2]
                    
                    folders.append(UnifiedFolder(
                        id=name,
                        name=name,
                        provider_type=ProviderType.APPLE,
                        is_inbox=name.upper() == "INBOX",
                        is_drafts=name.lower() in ("drafts", "draft"),
                        is_sent=name.lower() in ("sent", "sent items", "sent messages"),
                        is_trash=name.lower() in ("trash", "deleted messages"),
                        is_spam=name.lower() in ("junk", "spam"),
                        is_archive=name.lower() == "archive",
                    ))
            except Exception as e:
                logger.warning("Failed to parse folder", error=str(e))
        
        return folders
    
    async def create_folder(
        self,
        name: str,
        parent_id: str | None = None,
    ) -> UnifiedFolder:
        """Create a folder."""
        if not self._authenticated:
            await self.authenticate()
        
        imap = self._get_imap()
        loop = asyncio.get_event_loop()
        
        full_name = f"{parent_id}/{name}" if parent_id else name
        
        await loop.run_in_executor(
            None,
            lambda: imap.create(full_name)
        )
        
        return UnifiedFolder(
            id=full_name,
            name=name,
            provider_type=ProviderType.APPLE,
            parent_id=parent_id,
        )
    
    # =========================================================================
    # Cleanup
    # =========================================================================
    
    # =========================================================================
    # Calendar (CalDAV)
    # =========================================================================
    
    async def get_calendars(self) -> list[dict[str, Any]]:
        """
        Get all iCloud calendars.
        
        Returns:
            List of calendar info dicts
        """
        if not self._caldav:
            raise ValueError("CalDAV not initialized - authenticate first")
        
        calendars = await self._caldav.list_calendars()
        return [cal.to_dict() for cal in calendars]
    
    async def get_calendar_events(
        self,
        calendar_href: str | None = None,
        days: int = 30,
    ) -> list[dict[str, Any]]:
        """
        Get calendar events.
        
        Args:
            calendar_href: Specific calendar (None = first calendar)
            days: Number of days to look ahead
        
        Returns:
            List of event info dicts
        """
        if not self._caldav:
            raise ValueError("CalDAV not initialized - authenticate first")
        
        # Get calendar href if not specified
        if not calendar_href:
            calendars = await self._caldav.list_calendars()
            if not calendars:
                return []
            calendar_href = calendars[0].href
        
        from datetime import timedelta
        start = datetime.now(UTC)
        end = start + timedelta(days=days)
        
        events = await self._caldav.get_events(calendar_href, start, end)
        return [event.to_dict() for event in events]
    
    async def create_calendar_event(
        self,
        summary: str,
        start: datetime,
        end: datetime,
        *,
        calendar_href: str | None = None,
        description: str = "",
        location: str = "",
        attendees: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Create a calendar event.
        
        Args:
            summary: Event title
            start: Start time
            end: End time
            calendar_href: Calendar to add to (None = first calendar)
            description: Event description
            location: Event location
            attendees: List of attendee emails
        
        Returns:
            Created event info
        """
        if not self._caldav:
            raise ValueError("CalDAV not initialized - authenticate first")
        
        # Get calendar href if not specified
        if not calendar_href:
            calendars = await self._caldav.list_calendars()
            if not calendars:
                raise ValueError("No calendars found")
            calendar_href = calendars[0].href
        
        event = await self._caldav.create_event(
            calendar_href,
            summary,
            start,
            end,
            description=description,
            location=location,
            attendees=attendees,
        )
        
        return event.to_dict()
    
    # =========================================================================
    # Cleanup
    # =========================================================================
    
    async def close(self) -> None:
        """Close IMAP and CalDAV connections."""
        if self._imap:
            try:
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, self._imap.logout)
            except Exception:
                pass
            self._imap = None
        
        if self._caldav:
            await self._caldav.close()
            self._caldav = None
        
        self._authenticated = False
