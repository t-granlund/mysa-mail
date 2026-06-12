"""Architecture fitness functions for the honker engine migration.

These are the **enforceable** parts of HONKER_ARCHITECTURE_ADR.md.
They run in CI and prevent architectural drift.

See HONKER_ARCHITECTURE_IMPL.md §7 for the full specification.
"""

from __future__ import annotations

import ast
import pathlib
import re

ENGINE = pathlib.Path("mysa_mail/engine")
JOBS = ENGINE / "jobs"


def test_honker_only_imported_in_engine():
    """Honker is alpha — quarantine its import surface to mysa_mail/engine/."""
    for py in pathlib.Path("mysa_mail").rglob("*.py"):
        if py.is_relative_to(ENGINE):
            continue
        text = py.read_text()
        assert "import honker" not in text, f"{py} imports honker outside engine/"
        assert "from honker" not in text, f"{py} imports honker outside engine/"


def test_no_table_collides_with_honker_prefix():
    """Application tables must not start with _honker_."""
    import mysa_mail.storage.database as db

    for table in db.Base.metadata.tables:
        assert not table.startswith("_honker_"), (
            f"App table '{table}' collides with honker prefix"
        )


def test_idempotency_key_required_on_graph_payloads():
    """Every GraphOps payload TypedDict must declare idempotency_key + change_log_id."""
    src = (ENGINE / "queues.py").read_text()
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ClassDef)
            and node.name.startswith("Graph")
            and node.name.endswith("Payload")
        ):
            fields = {
                n.target.id
                for n in node.body
                if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)
            }
            assert "idempotency_key" in fields, f"{node.name} missing idempotency_key"
            assert "change_log_id" in fields, f"{node.name} missing change_log_id"


def test_scheduled_intervals_floor_30s():
    """No @every <30s schedules. Personal tool, not a real-time system."""
    src = (ENGINE / "scheduled.py").read_text()
    for m in re.finditer(r"every_s\s*\(\s*(\d+)\s*\)", src):
        n = int(m.group(1))
        assert n >= 30, f"Schedule with every_s({n}) below 30s floor"


def test_alpha_risk_ledger_present():
    """If we use a honker primitive, accept its risk in alpha_risk.py."""
    risk = (ENGINE / "alpha_risk.py").read_text()
    for token in (
        "HONKER_QUEUE_API_RISK_ACCEPTED",
        "HONKER_OUTBOX_API_RISK_ACCEPTED",
        "HONKER_EXTENSION_LOAD_RISK_ACCEPTED",
    ):
        assert token in risk, f"Missing ledger entry: {token}"


def test_change_log_table_exists_in_sqlalchemy():
    """ChangeLogDB model must be defined for the transactional outbox."""
    import mysa_mail.storage.database as db

    assert "change_log" in db.Base.metadata.tables, (
        "change_log table missing from SQLAlchemy models"
    )


def test_ai_local_first_default():
    """Cloud AI inference must be opt-in. ADR §7.1 — AI module finding."""
    from mysa_mail.config import Settings

    # Verify the setting exists and defaults to local-only
    fields = Settings.model_fields
    assert "ai_allow_cloud_inference" in fields, "ai_allow_cloud_inference setting missing"
    assert fields["ai_allow_cloud_inference"].default is False, (
        "ai_allow_cloud_inference must default to False"
    )


def test_no_dbos_scheduled_in_workflows():
    """@DBOS.scheduled decorators must be removed — honker owns scheduling now.

    Phase 2 migration: all scheduling moved to engine/scheduled.py.
    workflows/scheduled.py provides only pure business logic.
    """
    src = pathlib.Path("mysa_mail/workflows/scheduled.py").read_text()
    assert "@DBOS.scheduled" not in src, (
        "Found @DBOS.scheduled in workflows/scheduled.py — "
        "scheduling now lives in engine/scheduled.py"
    )
    assert "@DBOS.workflow" not in src, (
        "Found @DBOS.workflow in workflows/scheduled.py — "
        "scheduling now lives in engine/scheduled.py"
    )


def test_no_dbos_start_workflow_in_approval():
    """DBOS.start_workflow must not be called — expiry is now honker sweep.

    Phase 2 migration: approval expiry watcher replaced by
    periodic sweep in engine/scheduled.py.
    """
    src = pathlib.Path("mysa_mail/workflows/approval.py").read_text()
    assert "DBOS.start_workflow" not in src, (
        "Found DBOS.start_workflow in approval.py — "
        "expiry now handled by honker sweep_approval_expirations"
    )


def test_honker_scheduled_register_exists():
    """engine/scheduled.py must export register_schedules()."""
    import mysa_mail.engine.scheduled as mod

    assert hasattr(mod, "register_schedules"), (
        "engine/scheduled.py missing register_schedules()"
    )


def test_no_dbos_imports_in_codebase():
    """DBOS has been fully removed — no imports or references allowed.

    Phase 5 migration: honker replaces DBOS for all durable
    scheduling, queuing, and workflow state.
    """
    import subprocess
    result = subprocess.run(
        ["rg", "-t", "py", "-l", "dbos|DBOS", "mysa_mail/"],
        capture_output=True, text=True, cwd=pathlib.Path.cwd(),
    )
    matches = result.stdout.strip()
    assert not matches, (
        f"Found DBOS references in: {matches}. "
        "DBOS has been replaced by honker — remove all references."
    )


def test_ai_provider_defaults_local():
    """AI provider must default to 'local' — no cloud calls without consent.

    This ensures the default config keeps data on-device (Ollama)
    unless the user explicitly opts in with ai_allow_cloud_inference=True.
    """
    from mysa_mail.config import Settings

    # Create a Settings with defaults (no env overrides)
    defaults = Settings.model_fields["ai_provider"].default
    assert defaults == "local", (
        f"ai_provider default is {defaults!r}, expected 'local'. "
        "Cloud AI must require explicit opt-in."
    )

    cloud_consent = Settings.model_fields["ai_allow_cloud_inference"].default
    assert cloud_consent is False, (
        f"ai_allow_cloud_inference default is {cloud_consent!r}, expected False. "
        "Cloud AI must require explicit consent."
    )
