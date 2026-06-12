"""Architecture fitness functions: destructive routes MUST emit audit events.

Per `release-gate-arbiter`'s GATE_VERDICT.md caveat C-3, this fitness
function MUST cover more than just `messages.py`. The original P2 wiring
left `drafts.py::send_draft`, `accounts.py::add_*_account`, and
`accounts.py::remove_account` unprotected. This file now enforces audit
emission across all four route files that contain destructive mutations.

If you add a new destructive route to any tracked file, either wire one
of the audit helpers into its success path, or explicitly remove the
handler from `DESTRUCTIVE_HANDLERS_BY_FILE` with a written justification
in a code comment. Either way, the test fails loudly until you make a
conscious choice.

Maps to:
- BUILD_GOALS.md AC-P2-7 (architecture coverage for messages.py)
- GATE_VERDICT.md C-3 (extension to drafts.py + accounts.py)
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


# Map of (route_file_path -> set of destructive handler names that MUST emit).
DESTRUCTIVE_HANDLERS_BY_FILE: dict[Path, set[str]] = {
    REPO_ROOT / "mysa_mail" / "api" / "routes" / "messages.py": {
        "move_message",
        "archive_message",
        "delete_message",
        # categorize_message + batch_action have TODO(audit) breadcrumbs;
        # add them here when those land.
    },
    REPO_ROOT / "mysa_mail" / "api" / "routes" / "drafts.py": {
        "send_draft",  # EMAIL_SEND - the single most safety-critical route
    },
    REPO_ROOT / "mysa_mail" / "api" / "routes" / "accounts.py": {
        "add_microsoft_account",   # AUTH_LOGIN
        "add_google_account",      # AUTH_LOGIN
        "add_apple_account",       # AUTH_LOGIN
        "remove_account",          # AUTH_LOGOUT
    },
}

AUDIT_CALL_NAMES: set[str] = {
    "_emit_audit_safe",
    "_emit_auth_audit_safe",
    "log_event",
}


def _function_calls_any(func_node: ast.AsyncFunctionDef, names: set[str]) -> bool:
    for node in ast.walk(func_node):
        if isinstance(node, ast.Call):
            target = node.func
            if isinstance(target, ast.Name) and target.id in names:
                return True
            if isinstance(target, ast.Attribute) and target.attr in names:
                return True
    return False


def _async_funcs(tree: ast.Module) -> dict[str, ast.AsyncFunctionDef]:
    return {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, ast.AsyncFunctionDef)
    }


def _parse(route_file: Path) -> ast.Module:
    return ast.parse(route_file.read_text(encoding="utf-8"), filename=str(route_file))


_CASES: list[tuple[Path, str]] = [
    (file_path, handler)
    for file_path, handlers in DESTRUCTIVE_HANDLERS_BY_FILE.items()
    for handler in sorted(handlers)
]


@pytest.mark.parametrize(
    "route_file,handler_name",
    _CASES,
    ids=[f"{f.name}::{h}" for f, h in _CASES],
)
def test_destructive_route_emits_audit(route_file: Path, handler_name: str) -> None:
    """Every destructive route handler must call an audit emission function."""
    assert route_file.exists(), (
        f"Route file {route_file} not found. Update DESTRUCTIVE_HANDLERS_BY_FILE."
    )
    tree = _parse(route_file)
    funcs = _async_funcs(tree)
    assert handler_name in funcs, (
        f"Destructive handler '{handler_name}' not found in {route_file.name}."
    )
    handler = funcs[handler_name]
    assert _function_calls_any(handler, AUDIT_CALL_NAMES), (
        f"Destructive route handler '{handler_name}' in {route_file.name} does "
        f"not call any of {sorted(AUDIT_CALL_NAMES)}. Per requirements.md sec 1 "
        "+ GATE_CRITERIA.md + GATE_VERDICT.md C-3, every destructive mutation "
        "MUST emit an audit event. Add _emit_audit_safe(...) or "
        "_emit_auth_audit_safe(...) in the success path - AFTER the mutation, "
        "BEFORE the HTTP response. See peer handlers for the pattern."
    )


@pytest.mark.parametrize(
    "route_file,helper_name",
    [
        (REPO_ROOT / "mysa_mail" / "api" / "routes" / "messages.py", "_emit_audit_safe"),
        (REPO_ROOT / "mysa_mail" / "api" / "routes" / "drafts.py", "_emit_audit_safe"),
        (
            REPO_ROOT / "mysa_mail" / "api" / "routes" / "accounts.py",
            "_emit_auth_audit_safe",
        ),
    ],
    ids=[
        "messages.py::_emit_audit_safe",
        "drafts.py::_emit_audit_safe",
        "accounts.py::_emit_auth_audit_safe",
    ],
)
def test_helper_is_non_blocking(route_file: Path, helper_name: str) -> None:
    """Each audit helper wraps emission in try/except (non-blocking invariant)."""
    tree = _parse(route_file)
    funcs = _async_funcs(tree)
    assert helper_name in funcs, (
        f"Audit helper `{helper_name}` not found in {route_file.name}."
    )
    helper = funcs[helper_name]
    has_try_block = any(isinstance(n, ast.Try) for n in ast.walk(helper))
    assert has_try_block, (
        f"`{helper_name}` in {route_file.name} must wrap the audit call in "
        f"try/except so a logger failure cannot break the already-successful "
        f"mutation."
    )
