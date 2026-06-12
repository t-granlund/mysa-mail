"""Typed queue payload definitions — discriminated unions per provider.

Each payload is a ``TypedDict`` so the type checker enforces the contract
at enqueue time. No Pydantic, no codegen — just ``TypedDict`` (YAGNI).

Every Graph/GMail payload MUST include ``idempotency_key`` and
``change_log_id`` (enforced by fitness function).
"""

from __future__ import annotations

from typing import Literal, TypedDict


# ── Microsoft Graph payloads ────────────────────────────────────────────


class GraphMovePayload(TypedDict):
    """Move a message to a different folder."""

    op: Literal["move"]
    message_id: str
    destination_folder_id: str
    idempotency_key: str
    change_log_id: int


class GraphCategorizePayload(TypedDict):
    """Apply Outlook categories to a message."""

    op: Literal["categorize"]
    message_id: str
    categories: list[str]
    idempotency_key: str
    change_log_id: int


class GraphFlagPayload(TypedDict):
    """Flag or unflag a message."""

    op: Literal["flag"]
    message_id: str
    flag_status: str  # "flagged" | "notFlagged" | "complete"
    idempotency_key: str
    change_log_id: int


class GraphRuleCreatePayload(TypedDict):
    """Create an Outlook inbox rule."""

    op: Literal["create_rule"]
    rule_name: str
    conditions: dict
    actions: dict
    idempotency_key: str
    change_log_id: int


# Discriminated union — the ``op`` field selects the variant.
GraphOpsPayload = (
    GraphMovePayload
    | GraphCategorizePayload
    | GraphFlagPayload
    | GraphRuleCreatePayload
)


# ── GMail payloads (future — IMAP-based for v1) ─────────────────────────


class GmailLabelPayload(TypedDict):
    """Apply a Gmail label to a message."""

    op: Literal["label"]
    message_id: str
    label_ids: list[str]
    idempotency_key: str
    change_log_id: int


GmailOpsPayload = GmailLabelPayload


# ── Apple Mail payloads (future — IMAP-based for v1) ────────────────────


class AppleMovePayload(TypedDict):
    """Move a message via IMAP to a different mailbox."""

    op: Literal["move"]
    message_id: str
    destination_mailbox: str
    idempotency_key: str
    change_log_id: int


AppleOpsPayload = AppleMovePayload


# ── Unsubscribe payloads ─────────────────────────────────────────────────


class UnsubscribePayload(TypedDict):
    """Execute an unsubscribe action (HTTP GET or mailto)."""

    sender_email: str
    method: Literal["http_get", "mailto", "post"]
    url_or_email: str
    list_unsubscribe_header: str
    idempotency_key: str
    change_log_id: int
