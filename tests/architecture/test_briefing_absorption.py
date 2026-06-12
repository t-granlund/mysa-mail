"""Architecture fitness tests for ADR-001.

These don't prove business behavior. They prevent us from accidentally turning
this absorption into a cursed Rust-FFI chimera. You are welcome.
"""

from pathlib import Path

import pytest

pytestmark = pytest.mark.architecture


def test_briefing_absorption_module_exists() -> None:
    """ADR-001 requires a Python-native briefing module."""
    root = Path("mysa_mail/briefing")
    assert root.exists()
    assert (root / "models.py").exists()
    assert (root / "protocol.py").exists()
    assert (root / "service.py").exists()
    assert (root / "sources").exists()


def test_no_rust_ffi_in_mysa_mail() -> None:
    """ADR-001 rejects PyO3/cffi/ctypes embedding for this migration."""
    forbidden = ("pyo3", "maturin", "rustimport", "ctypes.CDLL", "cffi.FFI")
    violations: list[str] = []

    for py_file in Path("mysa_mail").rglob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        for token in forbidden:
            if token in text:
                violations.append(f"{py_file}: {token}")

    assert not violations


def test_briefing_models_include_schema_version_and_idempotency() -> None:
    """Durable scheduled work needs explicit schema + idempotency fields."""
    from mysa_mail.briefing.models import BRIEFING_SCHEMA_VERSION, Briefing, BriefingSlot

    briefing = Briefing(slot=BriefingSlot.MORNING, user_id="tyler")

    assert BRIEFING_SCHEMA_VERSION >= 1
    assert briefing.schema_version == BRIEFING_SCHEMA_VERSION
    assert briefing.idempotency_key.startswith("briefing:tyler:")


def test_briefing_service_tracks_partial_failures() -> None:
    """Source isolation is an architectural requirement, not a nice-to-have."""
    from mysa_mail.briefing.service import BriefingService

    source = Path("mysa_mail/briefing/service.py").read_text(encoding="utf-8")

    assert hasattr(BriefingService, "generate")
    assert "warnings" in source
    assert "SOURCE_FAILED" in source
