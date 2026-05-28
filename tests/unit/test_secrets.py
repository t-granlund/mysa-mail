"""Unit tests for mysa_mail.security.secrets.SecretBox.

Closes the test surface for GATE_CRITERIA AC-P3-13 (encryption at rest) and
AC-P3-14 (idempotent migration).
"""
from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from mysa_mail.security.secrets import (
    SecretBox,
    SecretBoxError,
    get_default_box,
    reset_default_box_for_tests,
)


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

    def test_decrypting_plaintext_is_noop(self, box_with_known_key: SecretBox) -> None:
        # Legacy plaintext that pre-dates the migration should flow through.
        assert box_with_known_key.decrypt("legacy-plaintext-token") == "legacy-plaintext-token"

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
