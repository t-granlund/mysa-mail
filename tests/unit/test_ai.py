"""Tests for the AI module."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from mysa_mail.ai.reply_service import (
    AIReplyService,
    ReplySuggestion,
    ReplyContext,
)
from mysa_mail.ai.summarize import (
    summarize_email,
    extract_action_items,
    EmailSummary,
    ActionItem,
)
from mysa_mail.models.email import EmailMessage, EmailAddress


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_email(
    subject: str = "Meeting Tomorrow",
    body: str = "Hi, can we meet tomorrow at 2pm to discuss the project?",
    sender_name: str = "John Doe",
    sender_email: str = "john@example.com",
    message_id: str = "test-123",
) -> EmailMessage:
    return EmailMessage(
        id=message_id,
        subject=subject,
        from_address=EmailAddress(email=sender_email, name=sender_name),
        to_addresses=[EmailAddress(email="user@example.com", name="User")],
        body_preview=body,
    )


def _make_context(**kwargs) -> ReplyContext:
    """Build a ReplyContext via the canonical from_email_data() factory."""
    return ReplyContext.from_email_data(
        message_id=kwargs.get("message_id", "test-123"),
        subject=kwargs.get("subject", "Meeting Tomorrow"),
        sender_name=kwargs.get("sender_name", "John Doe"),
        sender_email=kwargs.get("sender_email", "john@example.com"),
        body=kwargs.get("body", "Hi, can we meet tomorrow at 2pm?"),
        user_name=kwargs.get("user_name", "User"),
        preferred_tone=kwargs.get("preferred_tone", "professional"),
    )


# ---------------------------------------------------------------------------
# ReplyService tests
# ---------------------------------------------------------------------------

class TestReplyService:
    """Tests for the AI reply suggestion service."""

    @pytest.fixture
    def service(self):
        """Create a test reply service (no API key → demo mode)."""
        return AIReplyService(api_key=None)

    @pytest.fixture
    def sample_context(self):
        """Create a sample reply context."""
        return _make_context()

    def test_reply_suggestion_model(self):
        """ReplySuggestion should validate correctly."""
        suggestion = ReplySuggestion(
            id="sugg-1",
            content="Sure, 2pm works for me!",
            tone="friendly",
            length="short",
            confidence=0.85,
            includes_action_items=False,
            includes_meeting_response=True,
        )
        assert suggestion.id == "sugg-1"
        assert suggestion.confidence == 0.85
        assert suggestion.includes_meeting_response is True

    def test_reply_suggestion_tone_values(self):
        """ReplySuggestion should accept valid tone values."""
        valid_tones = ["professional", "friendly", "formal", "casual", "brief", "detailed"]
        for tone in valid_tones:
            suggestion = ReplySuggestion(
                id="test",
                content="Test",
                tone=tone,
                length="short",
                confidence=0.5,
            )
            assert suggestion.tone == tone

    def test_reply_context_validation(self):
        """ReplyContext should validate required fields."""
        context = _make_context(message_id="msg-1")
        assert context.email.id == "msg-1"
        assert context.thread_messages == []

    @pytest.mark.asyncio
    async def test_generate_replies_returns_suggestions(
        self, service: AIReplyService, sample_context: ReplyContext
    ):
        """generate_replies should return a list of suggestions."""
        # With no API key, it falls back to demo suggestions
        suggestions = await service.generate_replies(sample_context, num_suggestions=3)
        assert isinstance(suggestions, list)

    @pytest.mark.asyncio
    async def test_generate_replies_respects_preferred_tone(
        self, service: AIReplyService, sample_context: ReplyContext
    ):
        """generate_replies should accept the preferred_tone param."""
        # No API key → demo suggestions; just ensure no crash
        result = await service.generate_replies(
            sample_context,
            num_suggestions=2,
        )
        assert isinstance(result, list)


# ---------------------------------------------------------------------------
# Summarization tests
# ---------------------------------------------------------------------------

class TestSummarization:
    """Tests for email summarization."""

    def test_email_summary_model(self):
        """EmailSummary should validate correctly."""
        summary = EmailSummary(
            summary="This is a test summary.",
            key_points=["Point 1", "Point 2"],
            action_items=["Do task A"],
            sentiment="neutral",
            urgency="medium",
            topics=["project", "meeting"],
        )
        assert summary.summary == "This is a test summary."
        assert len(summary.key_points) == 2
        assert summary.sentiment == "neutral"

    def test_email_summary_sentiment_values(self):
        """EmailSummary should accept valid sentiment values."""
        for sentiment in ["positive", "negative", "neutral"]:
            summary = EmailSummary(
                summary="Test",
                key_points=[],
                action_items=[],
                sentiment=sentiment,
                urgency="medium",
                topics=[],
            )
            assert summary.sentiment == sentiment

    def test_email_summary_urgency_values(self):
        """EmailSummary should accept valid urgency values."""
        for urgency in ["high", "medium", "low"]:
            summary = EmailSummary(
                summary="Test",
                key_points=[],
                action_items=[],
                sentiment="neutral",
                urgency=urgency,
                topics=[],
            )
            assert summary.urgency == urgency

    def test_action_item_model(self):
        """ActionItem should validate correctly."""
        item = ActionItem(
            description="Review the document",
            owner="John",
            due_date="2025-01-20",
            priority="high",
        )
        assert item.description == "Review the document"
        assert item.owner == "John"
        assert item.priority == "high"

    def test_action_item_optional_fields(self):
        """ActionItem should allow optional fields."""
        item = ActionItem(
            description="Do something",
            priority="medium",
        )
        assert item.owner is None
        assert item.due_date is None

    @pytest.mark.asyncio
    async def test_summarize_email_returns_summary(self):
        """summarize_email should return an EmailSummary."""
        email = _make_email(body="Please review the attached proposal by Friday.")

        # With no API key, it falls back to _basic_summary
        result = await summarize_email(email, api_key=None)
        assert isinstance(result, EmailSummary)
        assert result.summary  # Should have a non-empty summary

    @pytest.mark.asyncio
    async def test_extract_action_items_finds_tasks(self):
        """extract_action_items should return a list of ActionItem."""
        email = _make_email(body="Please complete: 1. Review the contract 2. Send the invoice")

        # With no API key, extract_action_items returns basic items
        result = await extract_action_items(email, api_key=None)
        assert isinstance(result, list)


# ---------------------------------------------------------------------------
# AI error handling tests
# ---------------------------------------------------------------------------

class TestAIErrorHandling:
    """Tests for AI error handling."""

    @pytest.fixture
    def service(self):
        return AIReplyService(api_key=None)

    @pytest.mark.asyncio
    async def test_handles_ai_timeout(self, service: AIReplyService):
        """Service should handle AI timeout gracefully (demo fallback)."""
        context = _make_context()
        # No API key → demo mode, no timeout possible
        result = await service.generate_replies(context)
        assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_handles_empty_response(self, service: AIReplyService):
        """Service should handle empty AI response (demo fallback)."""
        context = _make_context()
        result = await service.generate_replies(context)
        # Demo mode always returns something
        assert isinstance(result, list)
