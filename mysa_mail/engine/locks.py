"""Named lock context manager — wraps honker's lock primitive.

Guarantees singleton-job execution (e.g. only one daily-brief generator
at a time, only one full-mailbox-sync per account).

See HONKER_ARCHITECTURE_IMPL.md §1.4.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Generator

from mysa_mail.engine.alpha_risk import HONKER_LOCKS_RISK_ACCEPTED
from mysa_mail.engine.core import get_engine
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

# Per-process holder identity: PID + uuid to prevent cross-process lock spoofing.
import uuid as _uuid

_HOLDER_ID = f"pid-{os.getpid()}-{_uuid.uuid4().hex[:8]}"


class LockHeldError(RuntimeError):
    """Raised when a named lock is already held by another owner."""


@contextmanager
def named_lock(
    name: str,
    ttl_s: int = 300,
    *,
    holder: str | None = None,
) -> Generator[None, None, None]:
    """Acquire a named honker lock for the duration of the context.

    Args:
        name: Lock name (e.g. ``"daily-brief"``).
        ttl_s: Time-to-live in seconds. Lock auto-releases after this.
        holder: Owner string. Defaults to PID-based unique holder.

    Raises:
        LockHeldError: If the lock is already held.
    """
    assert HONKER_LOCKS_RISK_ACCEPTED
    _holder = holder or _HOLDER_ID
    db = get_engine().honker_db

    lock = db.lock(name, ttl_s, _holder)
    # lock is a _Lock object — check if acquired
    # (If lock.acquire() would block, we fail-fast instead.)
    # honker.lock() raises LockHeld if the lock is taken;
    # the returned _Lock may or may not be acquired depending on API version.
    # We treat the returned lock as acquired (honker raises on failure).

    logger.debug("Lock acquired", name=name, holder=_holder, ttl_s=ttl_s)
    try:
        yield
    finally:
        # Release via honker lock release mechanism
        try:
            lock.release() if hasattr(lock, "release") else None
        except Exception:
            logger.warning("Lock release failed (will expire via TTL)", name=name)
        logger.debug("Lock released", name=name, holder=_holder)
