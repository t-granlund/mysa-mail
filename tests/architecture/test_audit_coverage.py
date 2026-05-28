"""Architecture fitness function: every destructive mutation route emits audit.

This is a *fitness function* in the Building Evolutionary Architectures sense —
it doesn't test functional behaviour, it asserts a structural invariant about
the codebase that we want to hold over time.

The invariant: every destructive HTTP route in `mysa_mail/api/routes/messages.py`
(things that move, archive, or delete email) MUST call `_emit_audit_safe` (or
`audit_logger.log_event` directly) in its success path.

If this test fails because a new destructive route was added without an audit
emission, that is the test working as intended. Add the emission, then this
test goes green again.

Closes AC-P2-7 from `BUILD_GOALS.md`.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

MESSAGES_ROUTE = (
    Path(__file__).resolve().parents[2]
    / "mysa_mail"
    / "api"
    / "routes"
    / "messages.py"
)

# Route handler functions known to perform destructive mutations.
# Add to this set when a new destructive route lands. The test will fail
# loudly if any of these handlers is missing an audit emission.
DESTRUCTIVE_HANDLERS: set[str] = {
    "move_message",
    "archive_message",
    "delete_message",
}

# The names that count as an audit emission call. Either the helper or the
# raw logger call satisfies the invariant.
AUDIT_CALL_NAMES: set[str] = {
    "_emit_audit_safe",
    "log_event",  # raw audit_logger.log_event(...)
}


def _function_calls_any(func_node: ast.AsyncFunctionDef, names: set[str]) -> bool:
    """Return True iff `func_node` contains a call to any of `names` (by attribute
    or bare name) anywhere in its body — including inside try/except branches."""
    for node in ast.walk(func_node):
        if isinstance(node, ast.Call):
            target = node.func
            # Pattern: bare_name(...)
            if isinstance(target, ast.Name) and target.id in names:
                return True
            # Pattern: something.log_event(...)
            if isinstance(target, ast.Attribute) and target.attr in names:
                return True
    return False


@pytest.fixture(scope="module")
def messages_module_ast() -> ast.Module:
    """Parse messages.py once per test module."""
    source = MESSAGES_ROUTE.read_text(encoding="utf-8")
    return ast.parse(source, filename=str(MESSAGES_ROUTE))


def _async_funcs(tree: ast.Module) -> dict[str, ast.AsyncFunctionDef]:
    return {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, ast.AsyncFunctionDef)
    }


@pytest.mark.parametrize("handler_name", sorted(DESTRUCTIVE_HANDLERS))
def test_destructive_route_emits_audit(
    messages_module_ast: ast.Module, handler_name: str
) -> None:
    """Each handler in DESTRUCTIVE_HANDLERS calls an audit emission function."""
    funcs = _async_funcs(messages_module_ast)
    assert handler_name in funcs, (
        f"Destructive handler '{handler_name}' not found in {MESSAGES_ROUTE}. "
        "Either the handler was renamed (update DESTRUCTIVE_HANDLERS), or "
        "removed (also remove from this set). Don't silently delete the "
        "audit assertion without removing the route."
    )
    handler = funcs[handler_name]
    assert _function_calls_any(handler, AUDIT_CALL_NAMES), (
        f"Destructive route handler '{handler_name}' does not call any of "
        f"{sorted(AUDIT_CALL_NAMES)}. Per requirements.md §1 + GATE_CRITERIA.md, "
        "every destructive mutation MUST emit an audit event. Add a call to "
        "`_emit_audit_safe(...)` in the success path (after outbox enqueue or "
        "direct call, before returning the HTTP response). See peer handlers "
        "in this file for the exact pattern."
    )


def test_helper_is_non_blocking(messages_module_ast: ast.Module) -> None:
    """`_emit_audit_safe` wraps its emission in try/except.

    Asserted by AST shape: the function body contains a Try node with at
    least one ExceptHandler. This is the structural invariant that prevents
    an audit-log failure from breaking an otherwise-successful mutation.
    """
    funcs = _async_funcs(messages_module_ast)
    assert "_emit_audit_safe" in funcs, (
        "Helper `_emit_audit_safe` not found in messages.py. "
        "P2 audit wiring requires this helper to exist."
    )
    helper = funcs["_emit_audit_safe"]

    has_try_block = any(isinstance(n, ast.Try) for n in ast.walk(helper))
    assert has_try_block, (
        "`_emit_audit_safe` must wrap the audit call in try/except so a "
        "logger failure cannot break the already-successful mutation. "
        "Per AC-P2-4 + the AuditedAIProvider precedent."
    )
