"""Search API endpoints.

This module provides endpoints for searching emails using
Microsoft Graph's search capabilities.
"""

from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from mysa_mail.api.deps import GraphDep, OrchestratorDep
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/search")


class SearchResult(BaseModel):
    """Single search result."""

    message_id: str
    subject: str
    sender: str
    received_at: str
    preview: str
    is_read: bool
    storage_bucket: str | None = None
    confidence: float | None = None


class SearchResponse(BaseModel):
    """Search response."""

    query: str
    results: list[SearchResult] = Field(default_factory=list)
    total: int = 0
    has_more: bool = False


@router.get("", response_model=SearchResponse)
async def search_emails(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(25, ge=1, le=100, description="Maximum results"),
    classify: bool = Query(False, description="Include classification"),
) -> SearchResponse:
    """Search emails using KQL query.

    Args:
        graph: Graph client for searching.
        orchestrator: Classification orchestrator.
        q: Search query string.
        limit: Maximum results to return.
        classify: Whether to include classification for results.

    Returns:
        SearchResponse with matching emails.
    """
    logger.info("Searching emails", query=q, limit=limit)

    messages = await graph.search_messages(q, limit=limit)

    results: list[SearchResult] = []
    for message in messages:
        storage_bucket = None
        confidence = None

        if classify:
            classification = await orchestrator.classify(message)
            storage_bucket = classification.storage_bucket.value
            confidence = classification.confidence

        result = SearchResult(
            message_id=message.id,
            subject=message.subject,
            sender=message.from_address.display if message.from_address else "Unknown",
            received_at=message.received_at.isoformat(),
            preview=message.body_preview[:200] if message.body_preview else "",
            is_read=message.is_read,
            storage_bucket=storage_bucket,
            confidence=confidence,
        )
        results.append(result)

    logger.info("Search complete", query=q, results=len(results))

    return SearchResponse(
        query=q,
        results=results,
        total=len(results),
        has_more=len(results) >= limit,
    )


@router.get("/by-sender")
async def search_by_sender(
    graph: GraphDep,
    sender: str = Query(..., description="Sender email or domain"),
    limit: int = Query(25, ge=1, le=100),
) -> SearchResponse:
    """Search emails by sender.

    Args:
        graph: Graph client for searching.
        sender: Sender email address or domain.
        limit: Maximum results.

    Returns:
        SearchResponse with emails from sender.
    """
    query = f"from:{sender}"
    messages = await graph.search_messages(query, limit=limit)

    results = [
        SearchResult(
            message_id=m.id,
            subject=m.subject,
            sender=m.from_address.display if m.from_address else "Unknown",
            received_at=m.received_at.isoformat(),
            preview=m.body_preview[:200] if m.body_preview else "",
            is_read=m.is_read,
        )
        for m in messages
    ]

    return SearchResponse(
        query=query,
        results=results,
        total=len(results),
        has_more=len(results) >= limit,
    )


@router.get("/by-subject")
async def search_by_subject(
    graph: GraphDep,
    subject: str = Query(..., description="Subject text to search"),
    limit: int = Query(25, ge=1, le=100),
) -> SearchResponse:
    """Search emails by subject.

    Args:
        graph: Graph client for searching.
        subject: Subject text to match.
        limit: Maximum results.

    Returns:
        SearchResponse with matching emails.
    """
    query = f"subject:{subject}"
    messages = await graph.search_messages(query, limit=limit)

    results = [
        SearchResult(
            message_id=m.id,
            subject=m.subject,
            sender=m.from_address.display if m.from_address else "Unknown",
            received_at=m.received_at.isoformat(),
            preview=m.body_preview[:200] if m.body_preview else "",
            is_read=m.is_read,
        )
        for m in messages
    ]

    return SearchResponse(
        query=query,
        results=results,
        total=len(results),
        has_more=len(results) >= limit,
    )
