"""Unit tests for mysa_mail.security.secrets.SecretBox.

Closes the test surface for:

* GATE_CRITERIA AC-P3-13 (encryption at rest)
* GATE_CRITERIA AC-P3-14 (idempotent migration)
* Personal-Assistant-gct AC (strict-mode reader, audit no-leak guarantee,
  per-key dedup, counter, encrypt-always-emits-sentinel)
"""
from __future__ import annotations

import asyncio
import os
import stat
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from cryptography.fernet import Fernet

from mysa_mail.security.secrets import (
    SecretBox,
    SecretBoxError,
    SecretBoxStrictViolation,
    _SENTINEL,
    get_default_box,
    get_legacy_plaintext_read_count,
    reset_default_box_for_tests,
    reset_observability_for_tests,
)


@pytest.fixture(autouse=True)
def _isolate_observability() -> None:
    """Every test gets a clean dedup set + counter.

    Without this fixture, the per-key dedup leaks across tests and only
    the first test that reads a given legacy key sees the WARN+audit fire.
    """
    reset_observability_for_tests()
    yield
    reset_observability_for_tests()


@pytest.fixture
def fresh_key_path(tmp_path: Path) -> Path:
    """Path to a non-existent key file in tmp."""
    return tmp_path / ".mysa_mail" / "secret.key"


@pytest.fixture
def box_with_known_key(tmp_path: Path) -> SecretBox:
    """SecretBox initialized with a known key (no disk I/O)."""
    return SecretBox(key=Fernet.generate_key(), key_path=tmp_path / "unused.key")


# ---------------------------------------------------------------- key resolution


class TestKeyResolution:
    def test_explicit_key_skips_disk_and_env(self, tmp_path: Path) -> None:
        key = Fernet.generate_key()
        unused = tmp_path / "should_not_exist.key"
        box = SecretBox(key=key, key_path=unused)
        # Disk file must NOT have been created.
        assert not unused.exists()
        # And it works.
        assert box.decrypt(box.encrypt("hello")) == "hello"

    def test_env_var_wins_over_disk(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Plant a stale key on disk.
        disk_path = tmp_path / "disk.key"
        disk_path.write_bytes(Fernet.generate_key())
        # Set env to a different key.
        env_key = Fernet.generate_key()
        monkeypatch.setenv("MYSA_SECRET_KEY", env_key.decode("ascii"))

        box = SecretBox(key_path=disk_path)
        # Encrypt with env-key, then verify a fresh box with the same env-key reads it.
        ciphertext = box.encrypt("secret")
        box2 = SecretBox(key_path=disk_path)
        assert box2.decrypt(ciphertext) == "secret"

    def test_first_run_creates_key_file_with_0600(
        self, fresh_key_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("MYSA_SECRET_KEY", raising=False)
        assert not fresh_key_path.exists()

        box = SecretBox(key_path=fresh_key_path)
        assert fresh_key_path.exists()
        # 0600 — owner read/write only.
        mode = stat.S_IMODE(fresh_key_path.stat().st_mode)
        assert mode == 0o600, f"expected 0o600, got {oct(mode)}"
        # And it actually works.
        assert box.decrypt(box.encrypt("x")) == "x"

    def test_invalid_env_key_raises_secretbox_error(
        self, fresh_key_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("MYSA_SECRET_KEY", "not-a-real-fernet-key")
        with pytest.raises(SecretBoxError) as exc_info:
            SecretBox(key_path=fresh_key_path)
        assert "Fernet" in str(exc_info.value)


# ---------------------------------------------------------------- encrypt / decrypt


class TestRoundTrip:
    def test_basic_round_trip(self, box_with_known_key: SecretBox) -> None:
        plaintext = "ya29.a0AfH6SMBxxxxx-this-is-a-fake-token"
        ciphertext = box_with_known_key.encrypt(plaintext)
        assert ciphertext is not None
        assert ciphertext != plaintext
        assert box_with_known_key.decrypt(ciphertext) == plaintext

    def test_none_passes_through(self, box_with_known_key: SecretBox) -> None:
        assert box_with_known_key.encrypt(None) is None
        assert box_with_known_key.decrypt(None) is None

    def test_empty_string_round_trips(self, box_with_known_key: SecretBox) -> None:
        # Edge case — empty string is valid plaintext.
        ciphertext = box_with_known_key.encrypt("")
        assert ciphertext is not None
        assert box_with_known_key.decrypt(ciphertext) == ""

    def test_unicode_round_trips(self, box_with_known_key: SecretBox) -> None:
        plaintext = "пароль-🔑-密码"
        assert box_with_known_key.decrypt(box_with_known_key.encrypt(plaintext)) == plaintext


# ---------------------------------------------------------------- idempotency (load-bearing for migration)


class TestIdempotency:
    """The migration in providers/manager.py depends on these properties.

    If any of these fail, a migration run will either corrupt data or
    silently double-encrypt. This is the load-bearing contract.
    """

    def test_encrypting_ciphertext_is_noop(self, box_with_known_key: SecretBox) -> None:
        once = box_with_known_key.encrypt("data")
        twice = box_with_known_key.encrypt(once)
        assert once == twice, "encrypt(encrypt(x)) must equal encrypt(x)"

    def test_decrypting_plaintext_is_noop_in_permissive_mode(
        self, box_with_known_key: SecretBox
    ) -> None:
        # Legacy plaintext that pre-dates the migration should flow through
        # in permissive mode (the default). The WARN+audit+counter behavior
        # is exhaustively covered by TestPermissivePlaintextRead below;
        # here we just assert the return-value contract.
        assert (
            box_with_known_key.decrypt("legacy-plaintext-token")
            == "legacy-plaintext-token"
        )

    def test_sentinel_detection(self) -> None:
        assert not SecretBox.is_encrypted(None)
        assert not SecretBox.is_encrypted("")
        assert not SecretBox.is_encrypted("regular-string")
        assert SecretBox.is_encrypted("enc::v1::anything-here")


# ---------------------------------------------------------------- error paths


class TestErrors:
    def test_wrong_key_raises_secretbox_error(self) -> None:
        box_a = SecretBox(key=Fernet.generate_key())
        box_b = SecretBox(key=Fernet.generate_key())
        ciphertext = box_a.encrypt("only-A-can-read")
        with pytest.raises(SecretBoxError):
            box_b.decrypt(ciphertext)


# ---------------------------------------------------------------- module-level singleton


class TestDefaultBox:
    def test_get_default_box_is_singleton(
        self, fresh_key_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Pin the key file location for the test.
        monkeypatch.setattr(
            "mysa_mail.security.secrets._DEFAULT_KEY_PATH", fresh_key_path
        )
        monkeypatch.delenv("MYSA_SECRET_KEY", raising=False)
        reset_default_box_for_tests()
        try:
            a = get_default_box()
            b = get_default_box()
            assert a is b
        finally:
            reset_default_box_for_tests()


# ─────────────────────────────────────────────────────────── strict-mode reader
# Personal-Assistant-gct: SecretBox strict-mode reader (closes round-3 C-R3-4)
#
# These tests assert the four planning-agent-blessed must-haves:
#   1. encrypt() always emits the sentinel
#   2. permissive mode warns + audits + increments counter
#   3. audit payload contains NO substring of the plaintext (no-leak guarantee)
#   4. strict mode raises SecretBoxStrictViolation on non-sentinel values
# Plus per-key dedup behavior.


class TestEncryptAlwaysEmitsSentinel:
    """Invariant: every encrypt() output starts with 'enc::v1::'.

    If this fails, the strict-mode reader will reject its own ciphertext —
    the load-bearing contract for the entire C-R3-4 design.
    """

    @pytest.mark.parametrize(
        "plaintext",
        [
            "simple",
            "",
            "with spaces and punctuation!",
            "unicode-пароль-🔑",
            "x" * 10_000,  # large value
            "already-looks-like-prefix-enc::v1::not-really",  # collision-y
        ],
    )
    def test_encrypt_emits_sentinel(
        self, box_with_known_key: SecretBox, plaintext: str
    ) -> None:
        ciphertext = box_with_known_key.encrypt(plaintext)
        assert ciphertext is not None
        assert ciphertext.startswith(_SENTINEL), (
            f"encrypt({plaintext!r}) returned {ciphertext!r} which lacks "
            f"the {_SENTINEL!r} sentinel — strict mode would reject this."
        )


class TestPermissivePlaintextRead:
    """In permissive mode, legacy plaintext reads emit WARN + audit + counter.

    These tests pin the observability contract from the gct ticket AC.
    """

    def test_returns_plaintext_unchanged(
        self, box_with_known_key: SecretBox
    ) -> None:
        assert (
            box_with_known_key.decrypt(
                "legacy-plaintext-token", secret_key="test.column"
            )
            == "legacy-plaintext-token"
        )

    def test_increments_counter(self, box_with_known_key: SecretBox) -> None:
        assert get_legacy_plaintext_read_count() == 0
        box_with_known_key.decrypt("legacy", secret_key="test.column")
        assert get_legacy_plaintext_read_count() == 1

    def test_emits_warn_log(
        self, box_with_known_key: SecretBox, capsys: pytest.CaptureFixture[str]
    ) -> None:
        # NOTE: structlog is configured with PrintLoggerFactory (see
        # mysa_mail/utils/logging.py), which writes directly to stdout —
        # NOT through stdlib logging. So caplog doesn't see these records;
        # we use capsys to inspect the printed output.
        box_with_known_key.decrypt(
            "super-secret-plaintext-value", secret_key="test.column"
        )
        captured = capsys.readouterr()
        combined = captured.out + captured.err
        assert "Legacy plaintext" in combined, (
            f"expected WARN log on legacy plaintext read, got: {combined!r}"
        )
        assert "test.column" in combined, (
            "WARN log must include secret_key for observability"
        )
        # No-leak: the plaintext value itself must not appear in the log line.
        assert "super-secret-plaintext-value" not in combined, (
            "WARN log leaked plaintext value"
        )

    def test_strict_mode_skips_observability(
        self,
        box_with_known_key: SecretBox,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # When strict mode is on, legacy reads raise — no counter increment,
        # because the raise prevents the record helper from running.
        monkeypatch.setattr(
            "mysa_mail.security.secrets._is_strict_mode", lambda: True
        )
        with pytest.raises(SecretBoxStrictViolation):
            box_with_known_key.decrypt("plaintext", secret_key="test.column")
        assert get_legacy_plaintext_read_count() == 0


class TestPerKeyDedup:
    """WARN + audit emit once per process per secret_key; counter increments always."""

    def test_repeated_reads_same_key_only_warn_once(
        self, box_with_known_key: SecretBox, capsys: pytest.CaptureFixture[str]
    ) -> None:
        for _ in range(5):
            box_with_known_key.decrypt("x", secret_key="hot.path.column")
        captured = capsys.readouterr()
        combined = captured.out + captured.err
        warn_count = combined.count("Legacy plaintext")
        assert warn_count == 1, (
            f"expected exactly 1 WARN across 5 repeated reads, got "
            f"{warn_count} (per-key dedup broken)"
        )
        # Counter, on the other hand, increments on every read.
        assert get_legacy_plaintext_read_count() == 5

    def test_different_keys_each_warn_once(
        self, box_with_known_key: SecretBox, capsys: pytest.CaptureFixture[str]
    ) -> None:
        for key in ("col.a", "col.b", "col.c"):
            box_with_known_key.decrypt("x", secret_key=key)
        captured = capsys.readouterr()
        combined = captured.out + captured.err
        warn_count = combined.count("Legacy plaintext")
        assert warn_count == 3, (
            f"expected 3 WARNs across 3 distinct keys, got {warn_count}"
        )
        assert get_legacy_plaintext_read_count() == 3


class TestStrictMode:
    """Strict mode raises SecretBoxStrictViolation on any non-sentinel value."""

    def test_raises_on_legacy_plaintext(
        self, box_with_known_key: SecretBox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            "mysa_mail.security.secrets._is_strict_mode", lambda: True
        )
        with pytest.raises(SecretBoxStrictViolation) as exc_info:
            box_with_known_key.decrypt("plaintext", secret_key="col.x")
        msg = str(exc_info.value)
        assert "col.x" in msg
        assert _SENTINEL in msg
        # Plaintext value MUST NOT appear in the error message.
        assert "plaintext" not in msg.lower().split(":")[-1] or "plaintext" not in msg.replace(
            "non-sentinel", ""
        ), "error message must not echo the plaintext value"

    def test_strict_violation_is_secretbox_error(self) -> None:
        # Inheritance is part of the contract — back-compat for callers that
        # only catch SecretBoxError.
        assert issubclass(SecretBoxStrictViolation, SecretBoxError)

    def test_strict_still_decrypts_valid_ciphertext(
        self, box_with_known_key: SecretBox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Strict mode rejects PLAINTEXT, not properly encrypted values.
        monkeypatch.setattr(
            "mysa_mail.security.secrets._is_strict_mode", lambda: True
        )
        ciphertext = box_with_known_key.encrypt("valid")
        assert box_with_known_key.decrypt(ciphertext, secret_key="col.x") == "valid"

    def test_strict_passes_none_through(
        self, box_with_known_key: SecretBox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            "mysa_mail.security.secrets._is_strict_mode", lambda: True
        )
        # None is the "no value" case, not a missing-encryption case.
        assert box_with_known_key.decrypt(None, secret_key="col.x") is None


class TestAuditNoLeakGuarantee:
    """The audit event for SECRET_LEGACY_PLAINTEXT_READ must never serialize
    the plaintext value, a hash of it, a prefix, or its length.

    This is the load-bearing security guarantee — if it breaks, every legacy
    read becomes a disclosure event in the audit log.
    """

    def test_audit_payload_excludes_plaintext(
        self, box_with_known_key: SecretBox
    ) -> None:
        """Run decrypt inside an event loop so the audit task is created,
        capture the task's payload, and assert the no-leak guarantee."""
        plaintext = "super-secret-do-not-leak-12345"

        class FakeAuditLogger:
            def __init__(self) -> None:
                self.captured: list[dict[str, Any]] = []

            async def log_event(self, event_type: Any, **kwargs: Any) -> str:
                self.captured.append({"event_type": event_type, **kwargs})
                return "fake-id"

        fake = FakeAuditLogger()

        async def runner() -> None:
            with patch(
                "mysa_mail.security.audit.get_audit_logger",
                return_value=fake,
            ):
                box_with_known_key.decrypt(plaintext, secret_key="col.x")
                # Let the fire-and-forget task run to completion.
                # asyncio.sleep(0) is not enough — the task body has its own
                # awaits internally. Yield a few times.
                for _ in range(3):
                    await asyncio.sleep(0)

        asyncio.run(runner())

        assert fake.captured, "audit event was not emitted"
        payload = fake.captured[0]
        details = payload.get("details", {})

        # The whole payload, serialized as a string, must not contain the
        # plaintext or any prefix of it (length >= 4 — short enough to be
        # cheap, long enough to catch substring leaks).
        serialized = repr(payload)
        assert plaintext not in serialized, (
            f"plaintext value appeared in audit payload: {serialized}"
        )
        for prefix_len in range(4, min(len(plaintext), 16)):
            assert plaintext[:prefix_len] not in serialized.replace(
                "col.x", ""
            ), f"plaintext prefix {plaintext[:prefix_len]!r} appeared in audit payload"

        # Schema check — exactly the pinned fields, nothing extra that could
        # carry value-derived data.
        assert set(details.keys()) == {"caller", "secret_key", "sentinel_expected"}
        assert details["secret_key"] == "col.x"
        assert details["sentinel_expected"] == _SENTINEL

    def test_decrypt_works_without_event_loop(
        self, box_with_known_key: SecretBox
    ) -> None:
        """Sync contexts (CLI tools, migration scripts) must not crash on
        the audit-emit path. We just verify the call returns and the
        counter still increments — the audit DB write is skipped silently."""
        result = box_with_known_key.decrypt("plaintext", secret_key="col.x")
        assert result == "plaintext"
        assert get_legacy_plaintext_read_count() == 1


class TestCounter:
    """The mysa_secrets_legacy_plaintext_reads_total counter accessor."""

    def test_count_total_across_modules(self, box_with_known_key: SecretBox) -> None:
        for key in ("a", "b", "c"):
            box_with_known_key.decrypt("x", secret_key=key)
        assert get_legacy_plaintext_read_count() == 3

    def test_count_filtered_by_module(self, box_with_known_key: SecretBox) -> None:
        box_with_known_key.decrypt("x", secret_key="a")
        # The caller-module label is derived from the call stack — we know
        # this test runs from tests.unit.test_secrets, so that's the bucket.
        # We don't assert the exact module name (brittle), but we assert
        # that ALL the count went somewhere, and that querying a fake
        # module returns 0.
        assert get_legacy_plaintext_read_count("nonexistent.module") == 0
        assert get_legacy_plaintext_read_count() == 1
