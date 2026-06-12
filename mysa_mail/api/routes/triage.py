"""Triage queue API endpoints.

This module provides endpoints for managing the email triage queue,
including fetching pending items and processing triage decisions.
"""

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from mysa_mail.api.deps import ApprovalWorkflowDep, GraphDep, OrchestratorDep
from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.classification import ClassificationResult
from mysa_mail.rules.change_set import ChangeSet
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/triage")


class TriageQueueItem(BaseModel):
    """Single item in the triage queue."""

    message_id: str
    subject: str
    sender: str
    preview: str
    classification: ClassificationResult
    suggested_action: str


class TriageQueue(BaseModel):
    """Triage queue response."""

    items: list[TriageQueueItem] = Field(default_factory=list)
    total_pending: int = 0
    requires_approval: int = 0


class TriageDecision(BaseModel):
    """User decision for a triage item."""

    message_id: str
    action: str  # accept, reject, defer, custom
    storage_bucket: StorageBucket | None = None
    action_buckets: list[ActionBucket] | None = None
    note: str | None = None


class TriageBatchRequest(BaseModel):
    """Batch triage request."""

    decisions: list[TriageDecision]


class TriageBatchResponse(BaseModel):
    """Batch triage response."""

    processed: int
    failed: int
    change_set_id: str
    errors: list[dict[str, Any]] = Field(default_factory=list)


@router.get("/queue", response_model=TriageQueue)
async def get_triage_queue(
    graph: GraphDep,
    orchestrator: OrchestratorDep,
    limit: int = 25,
) -> TriageQueue:
    """Get the current triage queue.

    Returns unclassified or low-confidence emails needing review.

    Args:
        graph: Graph client for fetching emails.
        orchestrator: Classification orchestrator.
        limit: Maximum items to return.

    Returns:
        TriageQueue with pending items.
    """
    logger.info("Fetching triage queue", limit=limit)

    # Fetch unread messages
    messages = await graph.get_unread_messages(limit=limit)

    items: list[TriageQueueItem] = []
    requires_approval = 0

    for message in messages:
        classification = await orchestrator.classify(message)

        # Only include items that need review
        if classification.requires_approval or classification.confidence < 0.8:
            requires_approval += 1 if classification.requires_approval else 0

            # Determine suggested action
            suggested = "review"
            if classification.confidence >= 0.7:
                suggested = f"accept:{classification.storage_bucket.value}"

            item = TriageQueueItem(
                message_id=message.id,
                subject=message.subject,
                sender=message.from_address.display if message.from_address else "Unknown",
                preview=message.body_preview[:300] if message.body_preview else "",
                classification=classification,
                suggested_action=suggested,
            )
            items.append(item)

    return TriageQueue(
        items=items,
        total_pending=len(items),
        requires_approval=requires_approval,
    )


@router.post("/process", response_model=TriageBatchResponse)
async def process_triage_decisions(
    request: TriageBatchRequest,
    graph: GraphDep,
    approval_workflow: ApprovalWorkflowDep,
) -> TriageBatchResponse:
    """Process a batch of triage decisions.

    Applies user decisions to categorize and route emails.

    Args:
        request: Batch of triage decisions.
        graph: Graph client for applying changes.
        approval_workflow: Approval workflow for tracking.

    Returns:
        TriageBatchResponse with processing results.
    """
    logger.info("Processing triage decisions", count=len(request.decisions))

    change_set = ChangeSet(name="Triage batch")
    errors: list[dict[str, Any]] = []
    processed = 0
    failed = 0

    for decision in request.decisions:
        try:
            if decision.action == "accept":
                # Accept the classification
                if decision.storage_bucket:
                    change_set.add_move(
                        message_id=decision.message_id,
                        target_folder=decision.storage_bucket.display_name,
                    )
                if decision.action_buckets:
                    categories = [ab.display_name for ab in decision.action_buckets]
                    change_set.add_categorize(
                        message_id=decision.message_id,
                        categories=categories,
                    )
                processed += 1

            elif decision.action == "reject":
                # User rejected - leave in inbox for manual handling
                processed += 1

            elif decision.action == "defer":
                # Defer for later review
                processed += 1

            else:
                errors.append(
                    {
                        "message_id": decision.message_id,
                        "error": f"Unknown action: {decision.action}",
                    }
                )
                failed += 1

        except Exception as e:
            logger.exception("Triage processing error", message_id=decision.message_id)
            errors.append(
                {
                    "message_id": decision.message_id,
                    "error_code": "PROCESSING_FAILED",
                }
            )
            failed += 1

    logger.info(
        "Triage processing complete",
        processed=processed,
        failed=failed,
        change_set_id=str(change_set.id),
    )

    return TriageBatchResponse(
        processed=processed,
        failed=failed,
        change_set_id=str(change_set.id),
        errors=errors,
    )


@router.get("/stats")
async def get_triage_stats(
    graph: GraphDep,
) -> dict[str, Any]:
    """Get triage queue statistics.

    Returns:
        Dictionary with queue statistics.
    """
    messages = await graph.get_unread_messages(limit=100)

    return {
        "total_unread": len(messages),
        "oldest_unread_hours": max((m.age_hours for m in messages), default=0),
        "high_importance": sum(1 for m in messages if m.is_urgent),
    }
