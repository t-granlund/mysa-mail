"""Service layer for Mysa Mail.

This package provides external service integrations:
- Email operations
- Brief generation
- Output formatting

Note: Some services require optional dependencies (httpx).
Use lazy imports when accessing services.
"""

from typing import Any

# Output contract (no external deps)
from mysa_mail.services.output_formatter import (
    ActionItem,
    ActionPriority,
    ApprovalItem,
    AutomationSummary,
    MysaMailOutput,
    OutputFormatter,
    SubscriptionRecommendation,
    Summary,
)

__all__ = [
    # Output Contract (always available)
    "MysaMailOutput",
    "OutputFormatter",
    "ActionItem",
    "ActionPriority",
    "Summary",
    "SubscriptionRecommendation",
    "AutomationSummary",
    "ApprovalItem",
]


# Lazy imports for services requiring optional deps
def __getattr__(name: str) -> Any:
    """Lazy import for services requiring external dependencies."""
    if name == "GraphClient":
        from mysa_mail.services.graph_client import GraphClient

        return GraphClient
    elif name == "BriefService":
        from mysa_mail.services.brief_service import BriefService

        return BriefService
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
