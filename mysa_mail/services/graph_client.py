"""GraphClient shim — delegates to ProviderManager.

Previously this was a native Microsoft Graph API client.
After removing the Microsoft provider, it now acts as a thin
adapter over the default ProviderManager account so that API
routes don't need an immediate rewrite.

TODO: Migrate routes to use ProviderManager directly and delete
this shim. See Personal-Assistant-cbc.
"""

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
from typing import Any

from mysa_mail.providers import get_provider_manager
from mysa_mail.providers.base import BaseProvider, UnifiedMessage, UnifiedFolder
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class EmailAddress:
    name: str = ""
    email: str = ""


@dataclass
class EmailMessage:
    """Minimal message model used by legacy route code."""

    id: str
    subject: str = ""
    body_preview: str = ""
    body_text: str = ""
    body_html: str = ""
    from_address: EmailAddress | None = None
    to_recipients: list[EmailAddress] | None = None
    received_at: str | None = None
    sent_at: str | None = None
    is_read: bool = False
    is_flagged: bool = False
    importance: str = "normal"
    conversation_id: str = ""
    has_attachments: bool = False
    categories: list[str] | None = None
    sender_domain: str = ""
    web_link: str = ""

    @classmethod
    def from_unified(cls, msg: UnifiedMessage) -> "EmailMessage":
        return cls(
            id=msg.id,
            subject=msg.subject,
            body_preview=msg.body_preview,
            body_text=msg.body_text,
            body_html=msg.body_html,
            from_address=EmailAddress(
                name=msg.from_name or "",
                email=msg.from_email or "",
            ),
            to_recipients=[
                EmailAddress(name=r.get("name", ""), email=r.get("email", ""))
                for r in (msg.to_recipients or [])
            ],
            received_at=msg.received_at.isoformat() if msg.received_at else None,
            sent_at=msg.sent_at.isoformat() if msg.sent_at else None,
            is_read=msg.is_read,
            is_flagged=msg.is_flagged,
            importance=msg.importance,
            conversation_id=msg.thread_id or msg.id,
            has_attachments=msg.has_attachments,
            categories=msg.categories or [],
            sender_domain=msg.from_email.split("@")[-1] if msg.from_email else "",
            web_link=msg.web_link or "",
        )


class GraphClientError(Exception):
    pass


class GraphClient:
    """Shim over ProviderManager.default provider.

    Maintains the old interface so route handlers continue to compile.
    """

    def __init__(self, auth: Any = None) -> None:
        self._provider: BaseProvider | None = None

    @classmethod
    def from_access_token(cls, token: str) -> "GraphClient":
        return cls()

    async def _get_provider(self) -> BaseProvider:
        if self._provider is None:
            mgr = get_provider_manager()
            self._provider = await mgr.get_provider()
        return self._provider

    async def close(self) -> None:
        self._provider = None

    async def __aenter__(self) -> "GraphClient":
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    # ------------------------------------------------------------------
    # User info
    # ------------------------------------------------------------------

    async def get_me(self) -> dict[str, Any]:
        provider = await self._get_provider()
        return {
            "mail": provider.config.email_address,
            "displayName": provider.config.display_name or provider.config.email_address,
        }

    # ------------------------------------------------------------------
    # Messages
    # ------------------------------------------------------------------

    async def get_inbox_messages(
        self, limit: int = 50, skip: int = 0, include_body: bool = False
    ) -> list[EmailMessage]:
        provider = await self._get_provider()
        msgs = await provider.get_messages(limit=limit, offset=skip, include_body=include_body)
        return [EmailMessage.from_unified(m) for m in msgs]

    async def get_unread_messages(self, limit: int = 50) -> list[EmailMessage]:
        provider = await self._get_provider()
        msgs = await provider.get_messages(limit=limit * 2, include_body=False)
        return [
            EmailMessage.from_unified(m) for m in msgs if not m.is_read
        ][:limit]

    async def get_message(self, message_id: str, include_body: bool = True) -> EmailMessage:
        provider = await self._get_provider()
        msg = await provider.get_message(message_id, include_body=include_body)
        return EmailMessage.from_unified(msg)

    async def search_messages(self, query: str, limit: int = 50) -> list[EmailMessage]:
        provider = await self._get_provider()
        msgs = await provider.search_messages(query, limit=limit)
        return [EmailMessage.from_unified(m) for m in msgs]

    async def mark_as_read(self, message_id: str, is_read: bool = True) -> None:
        provider = await self._get_provider()
        await provider.mark_read(message_id, is_read=is_read)

    async def move_message(self, message_id: str, folder_id: str) -> str:
        provider = await self._get_provider()
        return await provider.move_message(message_id, folder_id)

    async def delete_message(self, message_id: str) -> None:
        provider = await self._get_provider()
        await provider.delete_message(message_id)

    async def set_categories(self, message_id: str, categories: list[str]) -> None:
        logger.warning("set_categories is a no-op (Microsoft provider removed)")

    # ------------------------------------------------------------------
    # Drafts
    # ------------------------------------------------------------------

    async def create_draft(
        self,
        subject: str,
        body: str,
        to_recipients: list[str],
        cc_recipients: list[str] | None = None,
        body_type: str = "html",
    ) -> EmailMessage:
        provider = await self._get_provider()
        msg = await provider.create_draft(
            subject=subject,
            body=body,
            to_recipients=to_recipients,
            cc_recipients=cc_recipients,
            body_type=body_type,
        )
        return EmailMessage.from_unified(msg)

    async def send_draft(self, draft_id: str) -> str:
        provider = await self._get_provider()
        return await provider.send_draft(draft_id)

    async def update_draft(
        self,
        draft_id: str,
        subject: str | None = None,
        body: str | None = None,
        to_recipients: list[str] | None = None,
    ) -> EmailMessage:
        provider = await self._get_provider()
        msg = await provider.update_draft(
            draft_id=draft_id,
            subject=subject,
            body=body,
            to_recipients=to_recipients,
        )
        return EmailMessage.from_unified(msg)

    # ------------------------------------------------------------------
    # Folders
    # ------------------------------------------------------------------

    async def get_folders(self) -> list[UnifiedFolder]:
        provider = await self._get_provider()
        return await provider.get_folders()

    # ------------------------------------------------------------------
    # Threads (best-effort)
    # ------------------------------------------------------------------

    async def get_thread_messages(self, conversation_id: str, limit: int = 50) -> list[EmailMessage]:
        provider = await self._get_provider()
        # Best-effort: search for messages with matching thread_id
        with suppress(Exception):
            msgs = await provider.get_messages(limit=limit * 2)
            matched = [m for m in msgs if m.thread_id == conversation_id]
            if matched:
                return [EmailMessage.from_unified(m) for m in matched]
        # Fallback: return the single message if it exists
        with suppress(Exception):
            msg = await provider.get_message(conversation_id)
            return [EmailMessage.from_unified(msg)]
        return []

    # ------------------------------------------------------------------
    # Groups — Microsoft-only, now no-op
    # ------------------------------------------------------------------

    async def get_my_groups(self, limit: int = 50) -> list[dict[str, Any]]:
        logger.warning("get_my_groups is a no-op (Microsoft provider removed)")
        return []

    async def get_group(self, group_id: str) -> dict[str, Any]:
        raise GraphClientError("Microsoft Graph groups are not available")

    async def get_group_conversations(
        self, group_id: str, limit: int = 50
    ) -> list[dict[str, Any]]:
        logger.warning("get_group_conversations is a no-op (Microsoft provider removed)")
        return []

    async def get_group_threads(
        self, group_id: str, conversation_id: str, limit: int = 50
    ) -> list[dict[str, Any]]:
        logger.warning("get_group_threads is a no-op (Microsoft provider removed)")
        return []

    async def search_group(
        self, group_id: str, query: str, limit: int = 50
    ) -> list[dict[str, Any]]:
        logger.warning("search_group is a no-op (Microsoft provider removed)")
        return []

    async def search_all(self, query: str, limit: int = 50) -> list[dict[str, Any]]:
        return []

    # ------------------------------------------------------------------
    # Raw request — unsupported
    # ------------------------------------------------------------------

    async def _request(
        self, method: str, endpoint: str, **kwargs: Any
    ) -> dict[str, Any]:
        raise GraphClientError(
            "Raw Graph API requests are not available (Microsoft provider removed)"
        )


def get_graph_client() -> GraphClient:
    return GraphClient()


def get_graph_service() -> GraphClient:
    return GraphClient()
