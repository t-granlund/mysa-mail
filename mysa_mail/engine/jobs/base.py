"""Job handler base — idempotency-key helpers and the JobHandler protocol."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class JobHandler(Protocol):
    """Protocol for a job handler function.

    Every handler MUST:
    - Check idempotency_key before executing side effects.
    - Gate outbound API calls through the appropriate rate limiter.
    - Call job.ack() on success, job.retry() on transient failure.
    - Call job.ack() (not retry) on permanent failure after logging.
    """

    async def __call__(self, job: object, payload: dict) -> None: ...


def make_idempotency_key(prefix: str, *parts: str) -> str:
    """Build a deterministic idempotency key from operation parts.

    Example::

        key = make_idempotency_key("move", msg_id, folder_id)
        # → "move:AAMk...:AAMk_folders..."
    """
    return f"{prefix}:{':'.join(parts)}"
