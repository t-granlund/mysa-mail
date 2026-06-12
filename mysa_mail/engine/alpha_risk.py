"""Explicit per-primitive risk acceptance for honker alpha (0.2.x).

If honker breaks something, search this file for the primitive and you'll
find the original justification + the swap-out plan.

Rule: any flip from False → True requires an ADR amendment.
See HONKER_ARCHITECTURE_ADR.md §7.2.
"""

from typing import Final

# Queue (graph-ops, gmail-ops, apple-ops, unsubscribes)
HONKER_QUEUE_API_RISK_ACCEPTED: Final = True

# Transactional outbox: enqueue(..., tx=tx) atomic semantics
HONKER_OUTBOX_API_RISK_ACCEPTED: Final = True

# Scheduler: daily brief, engagement rescore, sweeps
HONKER_SCHEDULER_RISK_ACCEPTED: Final = True

# Named locks: daily-brief singleton, full-sync singleton
HONKER_LOCKS_RISK_ACCEPTED: Final = True

# Per-provider rate limiting (graph, gmail, anthropic-ai)
HONKER_RATELIMIT_RISK_ACCEPTED: Final = True

# Notify for WebSocket fan-out on inbox changes
HONKER_NOTIFY_RISK_ACCEPTED: Final = True

# Durable streams — NOT USED yet; durable replay not needed
HONKER_STREAMS_RISK_ACCEPTED: Final = False

# Loading libhonker_ext at connect time
HONKER_EXTENSION_LOAD_RISK_ACCEPTED: Final = True
