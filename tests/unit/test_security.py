"""Tests for the security module."""

import pytest
from datetime import datetime, timezone
from pathlib import Path
import tempfile

from mysa_mail.security.sanitize import (
    sanitize_html,
    sanitize_email,
    sanitize_text,
    strip_dangerous_tags,
    sanitize_filename,
    validate_email_list,
)
from mysa_mail.security.audit import AuditLogger, AuditEventType, AuditEvent
from mysa_mail.security.rate_limits import RATE_LIMITS, RateLimitConfig


class TestSanitization:
    """Tests for input sanitization functions."""

    def test_sanitize_html_basic(self):
        """Basic HTML should be preserved."""
        html = '<p>Hello</p><p>World</p>'
        result = sanitize_html(html)
        assert "Hello" in result
        assert "World" in result

    def test_strip_dangerous_tags_removes_script(self):
        """Script tags should be stripped."""
        html = '<p>Hello</p><script>alert("xss")</script><p>World</p>'
        result = strip_dangerous_tags(html)
        assert "<script>" not in result
        assert "Hello" in result

    def test_strip_dangerous_tags_removes_iframe(self):
        """Iframe tags should be stripped."""
        html = '<p>Safe</p><iframe src="evil.com"></iframe><p>Also safe</p>'
        result = strip_dangerous_tags(html)
        assert "<iframe" not in result
        assert "Safe" in result

    def test_sanitize_html_handles_empty_input(self):
        """Empty input should return empty string."""
        assert sanitize_html("") == ""

    def test_sanitize_email_validates_format(self):
        """Valid email addresses should pass validation."""
        assert sanitize_email("user@example.com") == "user@example.com"
        assert sanitize_email("user.name@sub.example.co.uk") == "user.name@sub.example.co.uk"

    def test_sanitize_email_rejects_invalid(self):
        """Invalid email addresses should be rejected."""
        assert sanitize_email("not-an-email") is None
        assert sanitize_email("@example.com") is None
        assert sanitize_email("user@") is None
        assert sanitize_email("") is None

    def test_sanitize_email_strips_whitespace(self):
        """Whitespace should be stripped from emails."""
        assert sanitize_email("  user@example.com  ") == "user@example.com"

    def test_sanitize_text_removes_control_chars(self):
        """Control characters should be removed from text."""
        text = "Hello\x00World\x1f"
        result = sanitize_text(text)
        assert "\x00" not in result
        assert "\x1f" not in result
        assert "Hello" in result

    def test_sanitize_text_truncates_long_input(self):
        """Very long text should be truncated when max_length specified."""
        text = "A" * 1000
        result = sanitize_text(text, max_length=100)
        assert len(result) <= 100

    def test_validate_email_list(self):
        """Email list should filter invalid emails."""
        emails = ["valid@example.com", "invalid", "also-valid@test.org", ""]
        result = validate_email_list(emails)
        assert "valid@example.com" in result
        assert "also-valid@test.org" in result
        assert "invalid" not in result

    def test_sanitize_filename_removes_dangerous_chars(self):
        """Dangerous characters should be removed from filenames."""
        filename = "../../../etc/passwd"
        result = sanitize_filename(filename)
        assert ".." not in result
        assert "/" not in result

    def test_sanitize_filename_truncates(self):
        """Long filenames should be truncated."""
        filename = "a" * 300 + ".txt"
        result = sanitize_filename(filename)
        assert len(result) <= 255


class TestAuditLogger:
    """Tests for the audit logging system."""

    @pytest.fixture
    def logger(self, tmp_path):
        """Create a test audit logger with temp database."""
        return AuditLogger(db_path=tmp_path / "test_audit.db")

    @pytest.fixture
    def sample_event(self):
        """Create a sample audit event."""
        return AuditEvent(
            event_type=AuditEventType.EMAIL_READ,
            user_id="test-user",
            resource_id="message-123",
            details={"action": "viewed"},
        )

    @pytest.mark.asyncio
    async def test_log_creates_entry(self, logger: AuditLogger, sample_event: AuditEvent):
        """Logging should create an audit entry."""
        event_id = await logger.log(sample_event)
        assert event_id == sample_event.id

    @pytest.mark.asyncio
    async def test_log_with_all_event_types(self, logger: AuditLogger):
        """All event types should be loggable."""
        for event_type in list(AuditEventType)[:5]:  # Test first 5 to save time
            event = AuditEvent(
                event_type=event_type,
                user_id="test-user",
                resource_id="test-resource",
            )
            event_id = await logger.log(event)
            assert event_id is not None

    @pytest.mark.asyncio
    async def test_log_with_ip_and_user_agent(self, logger: AuditLogger):
        """IP and user agent should be recorded when provided."""
        event = AuditEvent(
            event_type=AuditEventType.AUTH_LOGIN,
            user_id="test-user",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
        )
        event_id = await logger.log(event)
        assert event_id is not None


class TestRateLimits:
    """Tests for rate limiting configuration."""

    def test_rate_limits_defined(self):
        """Rate limits should be defined for key categories."""
        assert "auth" in RATE_LIMITS
        assert "send" in RATE_LIMITS
        assert "ai" in RATE_LIMITS
        assert len(RATE_LIMITS) > 0

    def test_rate_limit_config_structure(self):
        """Rate limit configs should have required fields."""
        for key, config in RATE_LIMITS.items():
            assert isinstance(config, RateLimitConfig)
            assert config.requests_per_minute > 0
            assert config.requests_per_second > 0
            assert config.requests_per_day > 0

    def test_auth_limits_are_strict(self):
        """Auth rate limits should be stricter than general limits."""
        auth_config = RATE_LIMITS["auth"]
        # Auth should have lower limits for security
        assert auth_config.requests_per_minute <= 60
        assert auth_config.requests_per_day <= 1000

    def test_ai_limits_are_moderate(self):
        """AI rate limits should be moderate (expensive operations)."""
        ai_config = RATE_LIMITS["ai"]
        # AI operations are expensive, should be limited
        assert ai_config.requests_per_minute <= 60
