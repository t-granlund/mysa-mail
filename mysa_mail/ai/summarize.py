"""Email summarization and analysis using AI.

Provides functions for:
- Single email summarization
- Thread summarization
- Action item extraction

All AI calls route through the provider abstraction
(mysa_mail.ai.provider), which dispatches to Ollama (local),
Anthropic, or OpenAI based on ``settings.ai_provider``.
"""

import json
from dataclasses import dataclass
from typing import Any, Literal

from mysa_mail.ai.provider import get_ai_provider, AIResponse
from mysa_mail.models.email import EmailMessage
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class EmailSummary:
    """Summary of an email."""

    summary: str  # 1-2 sentence summary
    key_points: list[str]  # Bullet points
    action_items: list[str]  # Things that need to be done
    sentiment: str  # positive, negative, neutral
    urgency: str  # high, medium, low
    topics: list[str]  # Main topics discussed

    def to_dict(self) -> dict[str, Any]:
        return {
            "summary": self.summary,
            "keyPoints": self.key_points,
            "actionItems": self.action_items,
            "sentiment": self.sentiment,
            "urgency": self.urgency,
            "topics": self.topics,
        }


@dataclass
class ActionItem:
    """An action item extracted from an email."""

    description: str
    owner: str | None = None
    due_date: str | None = None
    priority: Literal["low", "medium", "high"] = "medium"


@dataclass
class ThreadSummary:
    """Summary of an email thread."""

    summary: str  # Overall thread summary
    participants: list[str]  # Who's involved
    key_decisions: list[str]  # Decisions made
    open_questions: list[str]  # Unresolved questions
    action_items: list[str]  # Outstanding action items
    timeline: list[dict[str, str]]  # Key events in chronological order
    status: str  # resolved, pending, awaiting_response

    def to_dict(self) -> dict[str, Any]:
        return {
            "summary": self.summary,
            "participants": self.participants,
            "keyDecisions": self.key_decisions,
            "openQuestions": self.open_questions,
            "actionItems": self.action_items,
            "timeline": self.timeline,
            "status": self.status,
        }


async def summarize_email(
    email: EmailMessage,
) -> EmailSummary:
    """
    Generate a summary of a single email.

    Routes through the configured AI provider (Ollama by default,
    Anthropic/OpenAI if opted in). Falls back to basic summary if
    AI is unavailable.

    Args:
        email: The email to summarize

    Returns:
        EmailSummary with key information
    """
    provider = get_ai_provider()

    prompt = f"""Analyze this email and provide a structured summary.

EMAIL:
- From: {email.from_address.email if email.from_address else 'Unknown'}
- Subject: {email.subject or 'No subject'}
- Body: {email.body_content or email.body_preview or 'No content'}[:2000]

Provide a JSON response with:
{{
  "summary": "1-2 sentence summary",
  "key_points": ["point 1", "point 2"],
  "action_items": ["action 1", "action 2"],
  "sentiment": "positive|negative|neutral",
  "urgency": "high|medium|low",
  "topics": ["topic1", "topic2"]
}}

Respond ONLY with JSON."""

    result = await provider.complete(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=512,
        response_format="json",
    )

    if not result.text:
        logger.warning("AI returned empty text, falling back to basic summary")
        return _basic_summary(email)

    try:
        data = json.loads(result.text)
        return EmailSummary(
            summary=data.get("summary", ""),
            key_points=data.get("key_points", []),
            action_items=data.get("action_items", []),
            sentiment=data.get("sentiment", "neutral"),
            urgency=data.get("urgency", "medium"),
            topics=data.get("topics", []),
        )
    except (json.JSONDecodeError, KeyError) as e:
        logger.error("Failed to parse AI summary response", error=str(e))
        return _basic_summary(email)


async def summarize_thread(
    messages: list[EmailMessage],
) -> ThreadSummary:
    """
    Generate a summary of an email thread.

    Routes through the configured AI provider.

    Args:
        messages: List of messages in the thread (chronological order)

    Returns:
        ThreadSummary with key information
    """
    provider = get_ai_provider()

    if not messages:
        return _basic_thread_summary(messages)

    # Build thread representation
    thread_text = "\n\n".join(
        [
            f"From: {m.from_address.email if m.from_address else 'Unknown'}\n"
            f"Date: {m.received_at.isoformat() if m.received_at else 'Unknown'}\n"
            f"Content: {(m.body_preview or '')[:500]}"
            for m in messages[-10:]  # Limit to last 10 messages
        ]
    )

    prompt = f"""Analyze this email thread and provide a structured summary.

THREAD ({len(messages)} messages):
{thread_text}

Provide a JSON response with:
{{
  "summary": "Overall thread summary",
  "participants": ["person1@email.com", "person2@email.com"],
  "key_decisions": ["decision 1", "decision 2"],
  "open_questions": ["question 1"],
  "action_items": ["action 1"],
  "timeline": [{{"date": "date", "event": "what happened"}}],
  "status": "resolved|pending|awaiting_response"
}}

Respond ONLY with JSON."""

    result = await provider.complete(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1024,
        response_format="json",
    )

    if not result.text:
        logger.warning("AI returned empty text, falling back to basic thread summary")
        return _basic_thread_summary(messages)

    try:
        data = json.loads(result.text)
        return ThreadSummary(
            summary=data.get("summary", ""),
            participants=data.get("participants", []),
            key_decisions=data.get("key_decisions", []),
            open_questions=data.get("open_questions", []),
            action_items=data.get("action_items", []),
            timeline=data.get("timeline", []),
            status=data.get("status", "pending"),
        )
    except (json.JSONDecodeError, KeyError) as e:
        logger.error("Failed to parse AI thread summary", error=str(e))
        return _basic_thread_summary(messages)


async def extract_action_items(
    email: EmailMessage,
) -> list[dict[str, Any]]:
    """
    Extract action items from an email.

    Routes through the configured AI provider.

    Args:
        email: The email to analyze

    Returns:
        List of action items with owner, due date, description
    """
    provider = get_ai_provider()

    prompt = f"""Extract action items from this email.

EMAIL:
- From: {email.from_address.email if email.from_address else 'Unknown'}
- Subject: {email.subject or 'No subject'}
- Body: {email.body_content or email.body_preview or 'No content'}[:2000]

Provide a JSON response with:
{{
  "action_items": [
    {{
      "description": "What needs to be done",
      "owner": "Who should do it (if mentioned)",
      "due_date": "When it's due (if mentioned)",
      "priority": "high|medium|low"
    }}
  ]
}}

If no action items are found, return {{"action_items": []}}.
Respond ONLY with JSON."""

    result = await provider.complete(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=512,
        response_format="json",
    )

    if not result.text:
        return []

    try:
        data = json.loads(result.text)
        if not isinstance(data, dict):
            return []

        action_items = data.get("action_items", [])
        if not isinstance(action_items, list):
            return []

        return [item for item in action_items if isinstance(item, dict)]
    except (json.JSONDecodeError, KeyError) as e:
        logger.error("Failed to parse action items response", error=str(e))
        return []


def _basic_summary(email: EmailMessage) -> EmailSummary:
    """Generate basic summary without AI."""
    subject = email.subject or "No subject"
    sender = email.from_address.email if email.from_address else "Unknown sender"

    return EmailSummary(
        summary=f"Email from {sender} about: {subject}",
        key_points=[],
        action_items=[],
        sentiment="neutral",
        urgency="medium",
        topics=[],
    )


def _basic_thread_summary(messages: list[EmailMessage]) -> ThreadSummary:
    """Generate basic thread summary without AI."""
    if not messages:
        return ThreadSummary(
            summary="Empty thread",
            participants=[],
            key_decisions=[],
            open_questions=[],
            action_items=[],
            timeline=[],
            status="pending",
        )

    participants = list(
        set(m.from_address.email for m in messages if m.from_address and m.from_address.email)
    )

    subject = messages[0].subject or "No subject"

    return ThreadSummary(
        summary=f"Thread about: {subject} ({len(messages)} messages)",
        participants=participants,
        key_decisions=[],
        open_questions=[],
        action_items=[],
        timeline=[],
        status="pending",
    )
