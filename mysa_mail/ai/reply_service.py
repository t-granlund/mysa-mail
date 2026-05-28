"""AI Reply Service for Mysa Mail.

Generates smart reply suggestions using the configured AI provider
(Ollama by default, Anthropic/OpenAI if opted in).

Features:
- 3 reply suggestions per email (short, medium, detailed)
- Tone matching based on sender relationship
- Thread context awareness
- Action item recognition
- Meeting-aware responses
"""

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from mysa_mail.ai.provider import get_ai_provider, AIResponse
from mysa_mail.models.email import EmailMessage
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class ReplyTone(StrEnum):
    """Available reply tones."""
    PROFESSIONAL = "professional"
    FRIENDLY = "friendly"
    FORMAL = "formal"
    CASUAL = "casual"
    BRIEF = "brief"
    DETAILED = "detailed"


@dataclass
class ReplySuggestion:
    """A suggested reply."""
    
    id: str
    content: str
    tone: ReplyTone
    length: str  # "short", "medium", "long"
    confidence: float  # 0.0 to 1.0
    
    # Optional metadata
    includes_action_items: bool = False
    includes_meeting_response: bool = False
    includes_attachments: bool = False
    suggested_subject: str | None = None
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "content": self.content,
            "tone": self.tone.value,
            "length": self.length,
            "confidence": self.confidence,
            "includesActionItems": self.includes_action_items,
            "includesMeetingResponse": self.includes_meeting_response,
            "includesAttachments": self.includes_attachments,
            "suggestedSubject": self.suggested_subject,
        }


@dataclass
class ReplyContext:
    """Context for generating replies."""
    
    email: EmailMessage
    thread_messages: list[EmailMessage] = field(default_factory=list)
    sender_history: list[dict[str, Any]] = field(default_factory=list)  # Previous emails from sender
    user_name: str = "User"
    user_title: str | None = None
    preferred_tone: ReplyTone = ReplyTone.PROFESSIONAL
    include_signature: bool = True
    
    @classmethod
    def from_email_data(
        cls,
        *,
        message_id: str,
        subject: str,
        sender_name: str,
        sender_email: str,
        body: str,
        user_name: str = "User",
        preferred_tone: ReplyTone = ReplyTone.PROFESSIONAL,
    ) -> "ReplyContext":
        """Create context from primitive email data (for tests/convenience)."""
        email = EmailMessage(
            id=message_id,
            subject=subject,
            from_email=sender_email,
            from_name=sender_name,
            body_preview=body[:200],
            body_text=body,
            received_at=datetime.now(UTC),
        )
        return cls(
            email=email,
            user_name=user_name,
            preferred_tone=preferred_tone,
        )


class AIReplyService:
    """
    AI-powered reply suggestion service.

    Routes through the configured AI provider (Ollama by default,
    Anthropic/OpenAI if opted in). Falls back to demo suggestions
    when AI is unavailable.
    """

    def __init__(self) -> None:
        """Initialize the AI reply service."""
        self._provider = None
    
    @property
    def provider(self):
        """Lazy-load the AI provider."""
        if self._provider is None:
            self._provider = get_ai_provider()
        return self._provider

    async def close(self) -> None:
        """Close the AI provider client."""
        if self._provider and hasattr(self._provider, "close"):
            await self._provider.close()
    
    async def generate_replies(
        self,
        context: ReplyContext,
        num_suggestions: int = 3,
        tones: list[ReplyTone] | None = None,
    ) -> list[ReplySuggestion]:
        """
        Generate reply suggestions for an email.

        Routes through the configured AI provider. Falls back to
        demo suggestions when AI is unavailable.

        Args:
            context: Reply context including email and history
            num_suggestions: Number of suggestions to generate
            tones: Specific tones to generate (defaults to varied tones)

        Returns:
            List of ReplySuggestion objects
        """
        prompt = self._build_prompt(context, num_suggestions, tones)

        result = await self.provider.complete(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1024,
            response_format="json",
        )

        if not result.text:
            logger.warning("AI provider returned empty, using demo suggestions")
            return self._demo_suggestions(context)

        try:
            suggestions = self._parse_suggestions(result.text, context)
            logger.info(
                "Generated AI replies",
                count=len(suggestions),
                model=result.model,
                email_subject=context.email.subject[:50] if context.email.subject else None,
            )
            return suggestions
        except Exception as e:
            logger.error("AI reply parsing failed", error=str(e))
            return self._demo_suggestions(context)
    
    def _build_prompt(
        self,
        context: ReplyContext,
        num_suggestions: int,
        tones: list[ReplyTone] | None,
    ) -> str:
        """
        Build the prompt for the AI provider.
        """
        email = context.email
        
        # Build email context
        email_context = f"""
EMAIL TO REPLY TO:
- From: {email.from_address.email if email.from_address else 'Unknown'} ({email.from_address.name if email.from_address else ''})
- Subject: {email.subject or 'No subject'}
- Date: {email.received_at.isoformat() if email.received_at else 'Unknown'}
- Body Preview: {email.body_preview or email.body_content or 'No content'}[:500]
"""
        
        # Add thread context if available
        if context.thread_messages:
            thread_context = "\n\nTHREAD HISTORY (oldest to newest):\n"
            for i, msg in enumerate(context.thread_messages[-5:]):  # Last 5 messages
                sender = msg.from_address.email if msg.from_address else "Unknown"
                thread_context += f"{i+1}. From: {sender}\n   Preview: {msg.body_preview[:200] if msg.body_preview else 'N/A'}\n"
            email_context += thread_context
        
        # Determine tones to use
        if tones is None:
            tones = [ReplyTone.PROFESSIONAL, ReplyTone.FRIENDLY, ReplyTone.BRIEF]
        
        tone_descriptions = {
            ReplyTone.PROFESSIONAL: "Professional and businesslike",
            ReplyTone.FRIENDLY: "Warm and approachable",
            ReplyTone.FORMAL: "Very formal and proper",
            ReplyTone.CASUAL: "Casual and relaxed",
            ReplyTone.BRIEF: "Short and to the point",
            ReplyTone.DETAILED: "Comprehensive and thorough",
        }
        
        tone_instructions = "\n".join(
            f"- {i+1}. {tone.value}: {tone_descriptions.get(tone, tone.value)}"
            for i, tone in enumerate(tones[:num_suggestions])
        )
        
        prompt = f"""You are an AI email assistant helping to draft reply suggestions. 
Analyze the following email and generate {num_suggestions} different reply options.

{email_context}

USER CONTEXT:
- User Name: {context.user_name}
- User Title: {context.user_title or 'Not specified'}
- Preferred Tone: {ReplyTone(context.preferred_tone).value}

GENERATE {num_suggestions} REPLY SUGGESTIONS with these tones:
{tone_instructions}

For each reply:
1. Match the appropriate tone
2. Address any questions or requests in the original email
3. Keep replies concise but complete
4. If the email mentions meetings or deadlines, acknowledge them
5. If the email requires action items, address them

Format your response as JSON with this structure:
{{
  "suggestions": [
    {{
      "tone": "professional",
      "length": "short|medium|long",
      "content": "The reply text...",
      "includes_action_items": true/false,
      "includes_meeting_response": true/false
    }}
  ]
}}

Respond ONLY with the JSON, no other text."""
        
        return prompt
    
    def _parse_suggestions(
        self,
        content: str,
        context: ReplyContext,
    ) -> list[ReplySuggestion]:
        """
        Parse Claude's response into ReplySuggestion objects.
        """
        try:
            # Try to extract JSON from the response
            # Handle case where response might have markdown code blocks
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            
            data = json.loads(content.strip())
            suggestions_data = data.get("suggestions", [])
            
            suggestions = []
            for i, s in enumerate(suggestions_data):
                suggestions.append(ReplySuggestion(
                    id=f"ai-reply-{i+1}",
                    content=s.get("content", ""),
                    tone=ReplyTone(s.get("tone", "professional")),
                    length=s.get("length", "medium"),
                    confidence=0.85,  # Default confidence
                    includes_action_items=s.get("includes_action_items", False),
                    includes_meeting_response=s.get("includes_meeting_response", False),
                ))
            
            return suggestions
            
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning("Failed to parse AI response", error=str(e))
            return self._demo_suggestions(context)
    
    def _demo_suggestions(self, context: ReplyContext) -> list[ReplySuggestion]:
        """
        Generate demo suggestions when API is unavailable.
        """
        sender_name = (
            context.email.from_address.name 
            if context.email.from_address and context.email.from_address.name 
            else "there"
        )
        subject = context.email.subject or "your message"
        
        return [
            ReplySuggestion(
                id="demo-1",
                content=f"Hi {sender_name},\n\nThank you for your email regarding {subject}. I'll review this and get back to you shortly.\n\nBest regards,\n{context.user_name}",
                tone=ReplyTone.PROFESSIONAL,
                length="short",
                confidence=0.7,
            ),
            ReplySuggestion(
                id="demo-2",
                content=f"Hey {sender_name}!\n\nThanks for reaching out about {subject}. Let me take a look and I'll follow up with you soon.\n\nCheers,\n{context.user_name}",
                tone=ReplyTone.FRIENDLY,
                length="short",
                confidence=0.7,
            ),
            ReplySuggestion(
                id="demo-3",
                content=f"Received, thanks.",
                tone=ReplyTone.BRIEF,
                length="short",
                confidence=0.7,
            ),
        ]
    
    async def analyze_email(
        self,
        email: EmailMessage,
    ) -> dict[str, Any]:
        """
        Analyze an email for key information.
        
        Returns:
            Dict with analysis including:
            - sentiment: positive/negative/neutral
            - urgency: high/medium/low
            - action_items: list of extracted action items
            - key_dates: any dates/deadlines mentioned
            - meeting_request: whether this is a meeting request
        """
        # TODO: Implement full analysis with Claude
        # For now, return basic analysis
        return {
            "sentiment": "neutral",
            "urgency": "medium",
            "action_items": [],
            "key_dates": [],
            "meeting_request": False,
            "requires_response": True,
        }


# Global service instance
_ai_reply_service: AIReplyService | None = None


def get_ai_reply_service() -> AIReplyService:
    """Get the global AI reply service instance."""
    global _ai_reply_service
    if _ai_reply_service is None:
        _ai_reply_service = AIReplyService()
    return _ai_reply_service
