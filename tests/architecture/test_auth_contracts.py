"""Architecture fitness functions for the auth/credentials boundary.

These tests enforce code-level invariants that prevent regressions to the
plaintext-token storage problem identified in GATE_CRITERIA AC-P3-13/14.

Same pattern as `test_audit_coverage.py`: AST-walk the source tree and
fail loudly when an invariant is broken, instead of trusting reviewers to
catch it during PR review.

Invariants enforced:
    A1 — No raw `INSERT … access_token` or `UPDATE … access_token` SQL
         outside the manager's encrypted write path. (Pattern check.)
    A2 — ProviderManager._encrypt is called on every credential-bearing
         INSERT/UPDATE in manager.py.  (AST inspection.)
    A3 — `_ENCRYPTED_COLUMNS` is the single source of truth (no string
         duplication of column names in test/migration code).
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
MANAGER_PATH = REPO_ROOT / "mysa_mail" / "providers" / "manager.py"
PROVIDERS_DIR = REPO_ROOT / "mysa_mail" / "providers"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# ----------------------------------------------------------------- A1


@pytest.mark.parametrize("column", ["access_token", "refresh_token", "password"])
@pytest.mark.parametrize("verb", ["INSERT", "UPDATE", "REPLACE"])
def test_no_plaintext_credential_write_outside_manager(
    verb: str, column: str
) -> None:
    """No file under mysa_mail/ except manager.py may WRITE credentials to SQL.

    Catches the regression where a new provider gets added and its author
    copy-pastes a credential-writing SQL statement into a different file.

    The grid covers all three write verbs SQLite supports plus all three
    credential columns — 9 cells in total. Closes round-3 verdict caveat
    C-R3-2 ("regex caught INSERT but not UPDATE / REPLACE"). Without this,
    a line like `UPDATE accounts SET access_token = ?` outside manager.py
    would slip past the architecture fitness function.
    """
    pattern = re.compile(
        rf"{verb}\s+(?:INTO\s+)?accounts.*\b{column}\b",
        re.IGNORECASE | re.DOTALL,
    )
    offending: list[Path] = []
    for path in (REPO_ROOT / "mysa_mail").rglob("*.py"):
        if path == MANAGER_PATH:
            continue
        if "__pycache__" in path.parts:
            continue
        text = _read(path)
        if pattern.search(text):
            offending.append(path.relative_to(REPO_ROOT))
    assert not offending, (
        f"Plaintext SQL {verb} touching `{column}` found outside manager.py: "
        f"{offending}. All credential writes must go through "
        f"ProviderManager.register_account / update_tokens, which encrypt via "
        f"SecretBox before the SQL runs."
    )


# ----------------------------------------------------------------- A2


class _EncryptCallVisitor(ast.NodeVisitor):
    """Walk a function body and check for self._encrypt(...) calls."""

    def __init__(self) -> None:
        self.encrypt_calls = 0

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802 — ast API
        # Looking for `self._encrypt(...)` or `self._secret_box.encrypt(...)`.
        if isinstance(node.func, ast.Attribute) and node.func.attr in (
            "_encrypt",
            "encrypt",
        ):
            if isinstance(node.func.value, ast.Attribute) and node.func.value.attr in (
                "_secret_box",
            ):
                self.encrypt_calls += 1
            elif isinstance(node.func.value, ast.Name) and node.func.value.id == "self":
                self.encrypt_calls += 1
        self.generic_visit(node)


@pytest.mark.parametrize("func_name", ["register_account", "update_tokens"])
def test_manager_write_paths_call_encrypt(func_name: str) -> None:
    """The two credential-writing methods must invoke encrypt() at least once.

    If a future refactor moves the SQL out into a helper, update this test
    to walk the helper too.
    """
    tree = ast.parse(_read(MANAGER_PATH))
    for node in ast.walk(tree):
        if isinstance(node, ast.AsyncFunctionDef) and node.name == func_name:
            visitor = _EncryptCallVisitor()
            visitor.visit(node)
            assert visitor.encrypt_calls >= 1, (
                f"ProviderManager.{func_name} does not call self._encrypt(). "
                f"Credentials would be persisted in plaintext. See AC-P3-13."
            )
            return
    pytest.fail(f"Could not find {func_name} in manager.py — refactor drift?")


def test_migration_helper_exists() -> None:
    """AC-P3-14: an idempotent migration function must exist by name."""
    tree = ast.parse(_read(MANAGER_PATH))
    names = {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert "_migrate_plaintext_tokens" in names, (
        "ProviderManager._migrate_plaintext_tokens must exist (AC-P3-14)."
    )


# ----------------------------------------------------------------- A3


def test_encrypted_columns_constant_is_used() -> None:
    """_ENCRYPTED_COLUMNS is the canonical list; no shadow string literals.

    Soft check: the migration helper must reference _ENCRYPTED_COLUMNS by name
    instead of hard-coding the column tuple. Prevents a partial-update bug
    where someone adds a fourth credential column to register_account but
    forgets to add it to the migration.
    """
    source = _read(MANAGER_PATH)
    # The migration helper body must contain `_ENCRYPTED_COLUMNS`.
    # Use a deliberately tight slice — only look inside that function.
    migration_match = re.search(
        r"def _migrate_plaintext_tokens\(self\) -> None:.*?(?=\n    def |\nclass |\Z)",
        source,
        re.DOTALL,
    )
    assert migration_match, "Could not locate _migrate_plaintext_tokens body."
    assert "_ENCRYPTED_COLUMNS" in migration_match.group(0), (
        "_migrate_plaintext_tokens must iterate _ENCRYPTED_COLUMNS, not a "
        "hard-coded list. (Single source of truth for credential columns.)"
    )
