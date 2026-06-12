"""Per-provider rate limiters — scoped sliding windows via honker.

Graph (9000 req/10min), Gmail (2400 req/min), Anthropic AI (50 req/min).
Each limiter uses ``db.try_rate_limit(key, limit, window_s)``.

Workers gate every outbound API call through the appropriate limiter::

    if not GRAPH_LIMITER.try_acquire():
        job.retry(delay_s=15, error="rate-limited")
        return

See HONKER_ARCHITECTURE_IMPL.md §1.3.
"""

from __future__ import annotations

from mysa_mail.engine.alpha_risk import HONKER_RATELIMIT_RISK_ACCEPTED
from mysa_mail.engine.core import get_engine
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

assert HONKER_RATELIMIT_RISK_ACCEPTED


class ProviderRateLimiter:
    """Scoped sliding-window rate limiter backed by honker's rate_limit_try.

    Args:
        key: Unique rate limit bucket key (e.g. ``"graph-api"``).
        limit: Maximum requests allowed in the window.
        window_s: Window size in seconds.
    """

    def __init__(self, *, key: str, limit: int, window_s: int) -> None:
        self.key = key
        self.limit = limit
        self.window_s = window_s

    def try_acquire(self) -> bool:
        """Attempt to acquire one request slot.

        Returns:
            True if under the limit, False if at the limit.
        """
        db = get_engine().honker_db
        return bool(db.try_rate_limit(self.key, self.limit, self.window_s))

    def __repr__(self) -> str:
        return (
            f"ProviderRateLimiter(key={self.key!r}, "
            f"limit={self.limit}, window_s={self.window_s})"
        )


# ── Module-level singletons (created after engine init) ──────────────────
# These are lazy-initialized on first access to avoid import-time coupling.

_graph_limiter: ProviderRateLimiter | None = None
_gmail_limiter: ProviderRateLimiter | None = None
_anthropic_limiter: ProviderRateLimiter | None = None


def graph_limiter() -> ProviderRateLimiter:
    """Microsoft Graph rate limiter (9000 req / 10 min)."""
    global _graph_limiter
    if _graph_limiter is None:
        _graph_limiter = ProviderRateLimiter(
            key="graph-api", limit=9000, window_s=600
        )
    return _graph_limiter


def gmail_limiter() -> ProviderRateLimiter:
    """GMail rate limiter (2400 req / 60 s)."""
    global _gmail_limiter
    if _gmail_limiter is None:
        _gmail_limiter = ProviderRateLimiter(
            key="gmail-api", limit=2400, window_s=60
        )
    return _gmail_limiter


def anthropic_limiter() -> ProviderRateLimiter:
    """Anthropic AI rate limiter (50 req / 60 s)."""
    global _anthropic_limiter
    if _anthropic_limiter is None:
        _anthropic_limiter = ProviderRateLimiter(
            key="anthropic", limit=50, window_s=60
        )
    return _anthropic_limiter


def per_account_graph_limiter(account_id: str) -> ProviderRateLimiter:
    """Per-account Graph rate limiter."""
    return ProviderRateLimiter(
        key=f"graph-api:{account_id}", limit=9000, window_s=600
    )
