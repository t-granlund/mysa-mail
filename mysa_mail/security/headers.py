"""Security headers middleware for Mysa Mail.

Provides comprehensive HTTP security headers including:
- Content-Security-Policy (CSP)
- Strict-Transport-Security (HSTS)
- X-Content-Type-Options
- X-Frame-Options
- X-XSS-Protection
- Referrer-Policy
- Permissions-Policy
"""

from typing import Callable, Any
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


def get_csp_policy(nonce: str | None = None, report_only: bool = False) -> str:
    """
    Generate Content Security Policy header value.
    
    Args:
        nonce: Optional nonce for inline scripts (for SvelteKit)
        report_only: If True, only report violations, don't block
    
    Returns:
        CSP header value string
    """
    script_nonce = f" 'nonce-{nonce}'" if nonce else ""

    # Base policy - strict but allows necessary operations
    directives = [
        # Default: deny everything not explicitly allowed
        "default-src 'self'",
        
        # Scripts: self + nonce for inline (SvelteKit hydration)
        f"script-src 'self'{script_nonce} 'strict-dynamic'",
        
        # Styles: self + inline (needed for Tailwind/Svelte)
        "style-src 'self' 'unsafe-inline'",
        
        # Images: self + data URIs (for base64 images) + https
        "img-src 'self' data: https: blob:",
        
        # Fonts: self + common CDNs
        "font-src 'self' https://fonts.gstatic.com",
        
        # Connect: self + Microsoft Graph API + Azure AD
        "connect-src 'self' https://graph.microsoft.com https://login.microsoftonline.com wss:",
        
        # Frames: deny all framing (clickjacking protection)
        "frame-ancestors 'none'",
        
        # Forms: self only
        "form-action 'self'",
        
        # Base URI: self only (prevent base tag hijacking)
        "base-uri 'self'",
        
        # Object/embed: none (no plugins)
        "object-src 'none'",
        
        # Upgrade insecure requests in production
        "upgrade-insecure-requests",
    ]
    
    return "; ".join(directives)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware that adds comprehensive security headers to all responses.
    
    Security headers included:
    - Content-Security-Policy: Prevents XSS and injection attacks
    - Strict-Transport-Security: Forces HTTPS
    - X-Content-Type-Options: Prevents MIME sniffing
    - X-Frame-Options: Prevents clickjacking
    - X-XSS-Protection: Legacy XSS protection
    - Referrer-Policy: Controls referrer information
    - Permissions-Policy: Restricts browser features
    - Cache-Control: Prevents caching of sensitive data
    """
    
    def __init__(
        self,
        app: Any,
        enable_hsts: bool = True,
        hsts_max_age: int = 31536000,  # 1 year
        csp_report_only: bool = False,
        allowed_hosts: list[str] | None = None,
    ):
        """
        Initialize security headers middleware.
        
        Args:
            app: ASGI application
            enable_hsts: Enable HSTS header (disable for local dev)
            hsts_max_age: HSTS max-age in seconds
            csp_report_only: If True, use CSP report-only mode
            allowed_hosts: List of allowed hosts (for Host header validation)
        """
        super().__init__(app)
        self.enable_hsts = enable_hsts
        self.hsts_max_age = hsts_max_age
        self.csp_report_only = csp_report_only
        self.allowed_hosts = allowed_hosts or []
    
    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Any],
    ) -> Response:
        """
        Process request and add security headers to response.
        """
        # Validate host header if allowed_hosts is configured
        if self.allowed_hosts:
            host = request.headers.get("host", "").split(":")[0]
            if host and host not in self.allowed_hosts:
                logger.warning(
                    "Host header validation failed",
                    host=host,
                    allowed=self.allowed_hosts,
                )
                # Continue but log - could return 400 for stricter security
        
        # Process request
        response = await call_next(request)
        
        # Add security headers
        self._add_security_headers(response, request)
        
        return response
    
    def _add_security_headers(self, response: Response, request: Request) -> None:
        """
        Add all security headers to response.
        """
        headers = response.headers
        
        # Content Security Policy
        csp_header = "Content-Security-Policy-Report-Only" if self.csp_report_only else "Content-Security-Policy"
        headers[csp_header] = get_csp_policy()
        
        # HSTS (only for HTTPS)
        if self.enable_hsts:
            headers["Strict-Transport-Security"] = (
                f"max-age={self.hsts_max_age}; includeSubDomains; preload"
            )
        
        # Prevent MIME type sniffing
        headers["X-Content-Type-Options"] = "nosniff"
        
        # Prevent clickjacking (in addition to CSP frame-ancestors)
        headers["X-Frame-Options"] = "DENY"
        
        # Legacy XSS protection (for older browsers)
        headers["X-XSS-Protection"] = "1; mode=block"
        
        # Control referrer information
        headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Permissions Policy (formerly Feature-Policy)
        # Disable unnecessary browser features
        headers["Permissions-Policy"] = (
            "accelerometer=(), "
            "camera=(), "
            "geolocation=(), "
            "gyroscope=(), "
            "magnetometer=(), "
            "microphone=(), "
            "payment=(), "
            "usb=()"
        )
        
        # Cache control for API responses
        # Prevents caching of sensitive data
        if request.url.path.startswith("/api/"):
            headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
            headers["Pragma"] = "no-cache"
            headers["Expires"] = "0"
        
        # Cross-Origin headers for additional isolation
        headers["Cross-Origin-Embedder-Policy"] = "require-corp"
        headers["Cross-Origin-Opener-Policy"] = "same-origin"
        headers["Cross-Origin-Resource-Policy"] = "same-origin"
