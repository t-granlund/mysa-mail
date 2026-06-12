"""Mysa Mail engine — honker-backed durable task queue, scheduler, and outbox.

All honker API calls are quarantined to this package. If honker's alpha API
drifts, this is the one place to fix. Nothing outside this package imports
honker directly (enforced by fitness function).

See HONKER_ARCHITECTURE_ADR.md for the decision rationale.
See HONKER_ARCHITECTURE_IMPL.md for the full blueprint.
"""

from mysa_mail.engine.core import Engine, get_engine
from mysa_mail.engine.scheduled import register_schedules
from mysa_mail.engine.jobs.graph_ops import register_graph_tasks

__all__ = ["Engine", "get_engine", "register_schedules", "register_graph_tasks"]
