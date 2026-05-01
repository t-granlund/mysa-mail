"""Input sanitization utilities for Mysa Mail.

Provides functions to sanitize and validate user input to prevent:
- XSS (Cross-Site Scripting)
- SQL Injection (via parameterized queries)
- Path Traversal
- Email header injection
- HTML injection
"""

import html
import re
import unicodedata
from typing import Any
from pathlib import Path

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

# Email validation regex (RFC 5322 simplified)
EMAIL_REGEX = re.compile(
    r"^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
    r"(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$"
)

# Dangerous HTML tags to strip
DANGEROUS_TAGS = {
    "script", "iframe", "object", "embed", "form",
    "input", "button", "select", "textarea",
    "meta", "link", "base", "style",
    "applet", "frame", "frameset",
}

# Dangerous HTML attributes
DANGEROUS_ATTRS = {
    "onclick", "ondblclick", "onmousedown", "onmouseup", "onmouseover",
    "onmousemove", "onmouseout", "onkeydown", "onkeypress", "onkeyup",
    "onload", "onerror", "onunload", "onsubmit", "onreset", "onfocus",
    "onblur", "onchange", "onselect",
    "javascript:", "vbscript:", "data:",
}

# Characters that could be used for path traversal
PATH_TRAVERSAL_CHARS = {"..", "/", "\\", "~", "$", "%00"}


def sanitize_html(html_content: str, allow_basic_formatting: bool = True) -> str:
    """
    Sanitize HTML content to prevent XSS attacks.
    
    Args:
        html_content: Raw HTML content to sanitize
        allow_basic_formatting: If True, keep basic formatting tags (b, i, u, p, br, etc.)
    
    Returns:
        Sanitized HTML string
    """
    if not html_content:
        return ""
    
    # First pass: remove dangerous tags entirely
    sanitized = strip_dangerous_tags(html_content)
    
    # Second pass: remove dangerous attributes
    sanitized = _remove_dangerous_attributes(sanitized)
    
    # If not allowing formatting, escape everything
    if not allow_basic_formatting:
        sanitized = html.escape(sanitized)
    
    return sanitized


def strip_dangerous_tags(html_content: str) -> str:
    """
    Remove dangerous HTML tags from content.
    
    Args:
        html_content: HTML content to process
    
    Returns:
        HTML with dangerous tags removed
    """
    if not html_content:
        return ""
    
    # Build regex pattern for dangerous tags
    tags_pattern = "|".join(DANGEROUS_TAGS)
    
    # Remove opening tags with attributes
    pattern = re.compile(
        rf"<\s*({tags_pattern})\b[^>]*>",
        re.IGNORECASE
    )
    result = pattern.sub("", html_content)
    
    # Remove closing tags
    pattern = re.compile(
        rf"</\s*({tags_pattern})\s*>",
        re.IGNORECASE
    )
    result = pattern.sub("", result)
    
    return result


def _remove_dangerous_attributes(html_content: str) -> str:
    """
    Remove dangerous attributes from HTML tags.
    
    Args:
        html_content: HTML content to process
    
    Returns:
        HTML with dangerous attributes removed
    """
    if not html_content:
        return ""
    
    # Remove on* event handlers
    result = re.sub(
        r'\s+on\w+\s*=\s*["\'][^"\'>]*["\']',
        '',
        html_content,
        flags=re.IGNORECASE
    )
    
    # Remove javascript: and vbscript: URLs
    result = re.sub(
        r'(href|src|action)\s*=\s*["\']\s*(javascript|vbscript|data):[^"\'>]*["\']',
        '',
        result,
        flags=re.IGNORECASE
    )
    
    # Remove style attributes (could contain expression() in IE)
    result = re.sub(
        r'\s+style\s*=\s*["\'][^"\'>]*expression[^"\'>]*["\']',
        '',
        result,
        flags=re.IGNORECASE
    )
    
    return result


def sanitize_email(email: str) -> str | None:
    """
    Sanitize and validate an email address.
    
    Args:
        email: Email address to sanitize
    
    Returns:
        Sanitized email or None if invalid
    """
    if not email:
        return None
    
    # Strip whitespace
    email = email.strip().lower()
    
    # Normalize unicode
    email = unicodedata.normalize("NFKC", email)
    
    # Remove any control characters
    email = "".join(c for c in email if not unicodedata.category(c).startswith("C"))
    
    # Validate format
    if not EMAIL_REGEX.match(email):
        logger.warning("Invalid email format", email=email[:50])
        return None
    
    # Check length limits
    if len(email) > 254:
        logger.warning("Email too long", length=len(email))
        return None
    
    # Check for header injection attempts
    if any(c in email for c in "\r\n\t"):
        logger.warning("Potential email header injection", email=email[:50])
        return None
    
    return email


def validate_email_list(emails: list[str]) -> list[str]:
    """
    Validate and sanitize a list of email addresses.
    
    Args:
        emails: List of email addresses
    
    Returns:
        List of valid, sanitized emails (invalid ones removed)
    """
    valid_emails = []
    for email in emails:
        sanitized = sanitize_email(email)
        if sanitized:
            valid_emails.append(sanitized)
    
    return valid_emails


def sanitize_filename(filename: str, max_length: int = 255) -> str:
    """
    Sanitize a filename to prevent path traversal and injection.
    
    Args:
        filename: Original filename
        max_length: Maximum allowed length
    
    Returns:
        Safe filename string
    """
    if not filename:
        return "unnamed"
    
    # Normalize unicode
    filename = unicodedata.normalize("NFKC", filename)
    
    # Get just the filename, not the path
    filename = Path(filename).name
    
    # Remove null bytes
    filename = filename.replace("\x00", "")
    
    # Replace path separators
    filename = filename.replace("/", "_").replace("\\", "_")
    
    # Remove leading/trailing dots and spaces
    filename = filename.strip(". ")
    
    # Replace multiple consecutive dots
    while ".." in filename:
        filename = filename.replace("..", ".")
    
    # Remove control characters
    filename = "".join(
        c for c in filename 
        if not unicodedata.category(c).startswith("C")
    )
    
    # Limit to safe characters for cross-platform compatibility
    safe_chars = set(
        "abcdefghijklmnopqrstuvwxyz"
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "0123456789"
        ".-_"
    )
    filename = "".join(c if c in safe_chars else "_" for c in filename)
    
    # Truncate if too long
    if len(filename) > max_length:
        # Preserve extension if present
        parts = filename.rsplit(".", 1)
        if len(parts) == 2 and len(parts[1]) <= 10:
            name, ext = parts
            max_name = max_length - len(ext) - 1
            filename = f"{name[:max_name]}.{ext}"
        else:
            filename = filename[:max_length]
    
    # If nothing left, use default
    if not filename:
        filename = "unnamed"
    
    return filename


def sanitize_text(text: str, max_length: int | None = None) -> str:
    """
    Sanitize plain text input.
    
    Args:
        text: Text to sanitize
        max_length: Optional maximum length
    
    Returns:
        Sanitized text
    """
    if not text:
        return ""
    
    # Normalize unicode
    text = unicodedata.normalize("NFKC", text)
    
    # Remove control characters except newlines and tabs
    text = "".join(
        c for c in text 
        if not unicodedata.category(c).startswith("C") or c in "\n\r\t"
    )
    
    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    
    # Truncate if needed
    if max_length and len(text) > max_length:
        text = text[:max_length]
    
    return text


def escape_for_odata(value: str) -> str:
    """
    Escape a string for use in OData filter expressions.
    
    Prevents OData injection attacks.
    
    Args:
        value: String to escape
    
    Returns:
        Escaped string safe for OData filters
    """
    if not value:
        return ""
    
    # Double single quotes (OData escape sequence)
    return value.replace("'", "''")


def validate_graph_id(value: str, field_name: str = "ID") -> str:
    """
    Validate a Microsoft Graph API ID.
    
    Graph IDs are typically base64-encoded strings.
    
    Args:
        value: ID to validate
        field_name: Name for error messages
    
    Returns:
        Validated ID
    
    Raises:
        ValueError: If ID format is invalid
    """
    if not value:
        raise ValueError(f"{field_name} cannot be empty")
    
    # Graph IDs are alphanumeric with some special chars
    pattern = re.compile(r"^[A-Za-z0-9_=-]+$")
    if not pattern.match(value):
        raise ValueError(f"Invalid {field_name} format")
    
    # Reasonable length limit
    if len(value) > 1000:
        raise ValueError(f"{field_name} too long")
    
    return value
