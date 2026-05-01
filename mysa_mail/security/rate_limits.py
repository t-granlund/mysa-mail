"""Rate limiting configuration for Mysa Mail.

Provides endpoint-specific rate limiting configuration.
The actual rate limiting is handled by middleware.

Prevents:
- Abuse and DoS attacks
- Brute force attempts
- API quota exhaustion
- Resource exhaustion
"""

import time
from collections import defaultdict
from dataclasses import dataclass
from functools import wraps
from typing import Any, Callable

from starlette.requests import Request
from starlette.responses import JSONResponse

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class RateLimitConfig:
    """
    Rate limit configuration for an endpoint or group.
    
    Attributes:
        requests_per_minute: Max requests per minute
        requests_per_second: Max requests per second (burst)
        requests_per_day: Max requests per day
    """
    requests_per_minute: int = 60
    requests_per_second: int = 10
    requests_per_day: int = 10000


# Rate limits by endpoint category
RATE_LIMITS = {
    # Authentication endpoints - stricter limits
    "auth": RateLimitConfig(
        requests_per_minute=10,
        requests_per_second=3,
        requests_per_day=100,
    ),
    
    # Send operations - very strict
    "send": RateLimitConfig(
        requests_per_minute=5,
        requests_per_second=2,
        requests_per_day=500,
    ),
    
    # Write operations (create, update, delete)
    "write": RateLimitConfig(
        requests_per_minute=30,
        requests_per_second=5,
        requests_per_day=2000,
    ),
    
    # Read operations
    "read": RateLimitConfig(
        requests_per_minute=100,
        requests_per_second=20,
        requests_per_day=50000,
    ),
    
    # Search operations
    "search": RateLimitConfig(
        requests_per_minute=30,
        requests_per_second=5,
        requests_per_day=3000,
    ),
    
    # Bulk operations
    "bulk": RateLimitConfig(
        requests_per_minute=10,
        requests_per_second=2,
        requests_per_day=500,
    ),
    
    # Classification/AI operations (expensive)
    "ai": RateLimitConfig(
        requests_per_minute=20,
        requests_per_second=3,
        requests_per_day=1000,
    ),
}


class InMemoryRateLimiter:
    """
    Simple in-memory rate limiter.
    
    Uses a sliding window approach for rate limiting.
    For production, replace with Redis-based implementation.
    """
    
    def __init__(self):
        # Store request timestamps: {key: [timestamps]}
        self._requests: dict[str, list[float]] = defaultdict(list)
        self._cleanup_interval = 60  # Cleanup every 60 seconds
        self._last_cleanup = time.time()
    
    def _cleanup(self) -> None:
        """Remove old entries to prevent memory bloat."""
        now = time.time()
        if now - self._last_cleanup < self._cleanup_interval:
            return
        
        cutoff = now - 86400  # Keep only last 24 hours
        for key in list(self._requests.keys()):
            self._requests[key] = [
                t for t in self._requests[key] if t > cutoff
            ]
            if not self._requests[key]:
                del self._requests[key]
        
        self._last_cleanup = now
    
    def is_allowed(
        self,
        key: str,
        config: RateLimitConfig,
    ) -> tuple[bool, dict[str, Any]]:
        """
        Check if a request is allowed.
        
        Args:
            key: Unique identifier (e.g., IP or user ID)
            config: Rate limit configuration
        
        Returns:
            Tuple of (is_allowed, info_dict)
        """
        self._cleanup()
        
        now = time.time()
        timestamps = self._requests[key]
        
        # Count requests in different windows
        one_second_ago = now - 1
        one_minute_ago = now - 60
        one_day_ago = now - 86400
        
        requests_last_second = sum(1 for t in timestamps if t > one_second_ago)
        requests_last_minute = sum(1 for t in timestamps if t > one_minute_ago)
        requests_last_day = sum(1 for t in timestamps if t > one_day_ago)
        
        # Check limits
        info = {
            "requests_last_second": requests_last_second,
            "requests_last_minute": requests_last_minute,
            "requests_last_day": requests_last_day,
            "limit_second": config.requests_per_second,
            "limit_minute": config.requests_per_minute,
            "limit_day": config.requests_per_day,
        }
        
        if requests_last_second >= config.requests_per_second:
            info["exceeded"] = "second"
            info["retry_after"] = 1
            return False, info
        
        if requests_last_minute >= config.requests_per_minute:
            info["exceeded"] = "minute"
            info["retry_after"] = 60
            return False, info
        
        if requests_last_day >= config.requests_per_day:
            info["exceeded"] = "day"
            info["retry_after"] = 3600  # Suggest retry in an hour
            return False, info
        
        # Request is allowed, record it
        timestamps.append(now)
        
        info["remaining_second"] = config.requests_per_second - requests_last_second - 1
        info["remaining_minute"] = config.requests_per_minute - requests_last_minute - 1
        info["remaining_day"] = config.requests_per_day - requests_last_day - 1
        
        return True, info


# Global rate limiter instance
_rate_limiter: InMemoryRateLimiter | None = None


def get_rate_limiter() -> InMemoryRateLimiter:
    """Get the global rate limiter instance."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = InMemoryRateLimiter()
    return _rate_limiter


def get_request_key(request: Request) -> str:
    """
    Get rate limit key from request.
    
    Uses user ID if authenticated, otherwise IP address.
    """
    # Try to get user from request state
    user_id = getattr(request.state, "user_id", None)
    if user_id:
        return f"user:{user_id}"
    
    # Try to get from Authorization header
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        import hashlib
        token_hash = hashlib.sha256(auth_header[7:].encode()).hexdigest()[:16]
        return f"token:{token_hash}"
    
    # Fall back to IP
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        ip = forwarded.split(",")[0].strip()
    else:
        ip = request.client.host if request.client else "unknown"
    
    return f"ip:{ip}"


def rate_limit_exceeded_response(
    info: dict[str, Any],
) -> JSONResponse:
    """
    Create rate limit exceeded response.
    """
    return JSONResponse(
        status_code=429,
        content={
            "detail": "Rate limit exceeded. Please slow down.",
            "error_code": "RATE_LIMIT_EXCEEDED",
            "exceeded_limit": info.get("exceeded"),
            "retry_after": info.get("retry_after", 60),
        },
        headers={
            "Retry-After": str(info.get("retry_after", 60)),
        },
    )


def get_endpoint_limits(category: str) -> RateLimitConfig:
    """
    Get rate limits for an endpoint category.
    
    Args:
        category: Endpoint category (auth, send, write, read, search, bulk, ai)
    
    Returns:
        RateLimitConfig for the category
    """
    return RATE_LIMITS.get(category, RATE_LIMITS["read"])
