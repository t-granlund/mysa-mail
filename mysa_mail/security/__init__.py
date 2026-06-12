"""Security module for Mysa Mail.

Provides comprehensive security features including:
- Content Security Policy (CSP) headers
- Security headers middleware
- Input sanitization utilities
- Audit logging
- Rate limiting configuration
"""

from mysa_mail.security.headers import SecurityHeadersMiddleware, get_csp_policy
from mysa_mail.security.sanitize import (
    sanitize_html,
    sanitize_email,
    sanitize_filename,
    validate_email_list,
    strip_dangerous_tags,
)
from mysa_mail.security.audit import (
    AuditLogger,
    AuditEvent,
    AuditEventType,
    get_audit_logger,
)
from mysa_mail.security.rate_limits import (
    RateLimitConfig,
    RATE_LIMITS,
    InMemoryRateLimiter,
    get_rate_limiter,
    get_endpoint_limits,
    get_request_key,
)

__all__ = [
    # Headers
    "SecurityHeadersMiddleware",
    "get_csp_policy",
    # Sanitization
    "sanitize_html",
    "sanitize_email",
    "sanitize_filename",
    "validate_email_list",
    "strip_dangerous_tags",
    # Audit
    "AuditLogger",
    "AuditEvent",
    "AuditEventType",
    "get_audit_logger",
    # Rate Limiting
    "RateLimitConfig",
    "RATE_LIMITS",
    "InMemoryRateLimiter",
    "get_rate_limiter",
    "get_endpoint_limits",
    "get_request_key",
]
