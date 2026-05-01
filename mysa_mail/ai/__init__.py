"""AI module for Mysa Mail.

Provides AI-powered features including:
- Smart reply suggestions
- Email summarization
- Action item extraction
- Thread analysis
- Tone matching
"""

from mysa_mail.ai.reply_service import (
    AIReplyService,
    ReplySuggestion,
    ReplyTone,
    get_ai_reply_service,
)
from mysa_mail.ai.summarize import (
    summarize_email,
    summarize_thread,
    extract_action_items,
)

__all__ = [
    "AIReplyService",
    "ReplySuggestion",
    "ReplyTone",
    "get_ai_reply_service",
    "summarize_email",
    "summarize_thread",
    "extract_action_items",
]
