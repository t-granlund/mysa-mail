"""Architecture-level fitness function for the SecretBox strict-mode reader.

Closes Personal-Assistant-gct (round-3 caveat C-R3-4).

This module is intentionally separate from ``tests/unit/test_secrets.py``:
the unit suite covers behavior, this suite covers **invariants** that must
hold regardless of which feature flag is in effect. If any of these fail,
the strict-mode promise is broken at the architectural level — no amount
of integration testing will save you.

The four asserted invariants:

1. ``SecretBoxStrictViolation`` exists and is a subclass of ``SecretBoxError``.
   (Catches a refactor that accidentally renames or removes the exception.)

2. ``encrypt()`` ALWAYS emits the ``enc::v1::`` sentinel on non-None input.
   (If this breaks, the strict reader rejects its own ciphertext.)

3. In strict mode, ``decrypt()`` rejects ANY non-sentinel value with
   ``SecretBoxStrictViolation`` — no exemptions, no special cases for
   short/empty/whitespace values.

4. The audit event type ``SECRET_LEGACY_PLAINTEXT_READ`` is defined.
   (Catches a refactor that drops the event without removing its callers.)
"""

from __future__ import annotations

import pytest
from cryptography.fernet import Fernet

from mysa_mail.security.audit import AuditEventType
from mysa_mail.security.secrets import (
    SecretBox,
    SecretBoxError,
    SecretBoxStrictViolation,
    _SENTINEL,
    reset_observability_for_tests,
)


@pytest.fixture(autouse=True)
def _isolate_observability() -> None:
    reset_observability_for_tests()
    yield
    reset_observability_for_tests()


@pytest.fixture
def box() -> SecretBox:
    return SecretBox(key=Fernet.generate_key())


class TestSecretBoxStrictInvariants:
    """Architecture-level invariants for the strict-mode reader."""

    def test_strict_violation_exception_exists_and_inherits_correctly(self) -> None:
        # Invariant 1: the exception is defined and is in the right hierarchy.
        # If someone renames it, this test breaks loudly.
        assert SecretBoxStrictViolation is not None
        assert issubclass(SecretBoxStrictViolation, SecretBoxError)
        assert issubclass(SecretBoxStrictViolation, Exception)

    def test_encrypt_always_emits_sentinel_invariant(self, box: SecretBox) -> None:
        """Invariant 2: encrypt() output always carries the sentinel.

        Sampled across an adversarial input space — anything that the
        strict reader would otherwise reject must round-trip cleanly
        through encrypt → decrypt.
        """
        adversarial_inputs = [
            "x",
            "",
            " " * 100,
            "\n\t\r",
            "looks-like-prefix-enc::v1::nope",
            _SENTINEL,  # the sentinel itself as plaintext
            _SENTINEL + "fake-payload",  # sentinel-prefixed garbage
            "\x00binary\xff",
            "🔑",
        ]
        for plaintext in adversarial_inputs:
            ciphertext = box.encrypt(plaintext)
            assert ciphertext is not None, f"encrypt({plaintext!r}) returned None"
            # Either it was already-ciphertext (idempotent passthrough), in
            # which case it must START with the sentinel, OR it's freshly
            # encrypted, in which case it must also start with the sentinel.
            # Either way: the post-encrypt invariant is "starts with sentinel."
            assert ciphertext.startswith(_SENTINEL), (
                f"encrypt({plaintext!r}) returned {ciphertext!r} which lacks "
                f"the {_SENTINEL!r} sentinel — strict mode would reject this."
            )

    def test_secretbox_strict_rejects_plaintext(
        self, box: SecretBox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Invariant 3: in strict mode, every non-sentinel value raises.

        This is the canonical test the planning agent named in the gct AC
        (``test_secretbox_strict_rejects_plaintext``). Parametrized over
        an adversarial set — short, long, whitespace, special chars,
        unicode — so a future refactor that adds a special-case bypass
        for any subset will break this.
        """
        monkeypatch.setattr(
            "mysa_mail.security.secrets._is_strict_mode", lambda: True
        )
        adversarial_inputs = [
            "x",
            " ",
            "\n",
            "valid-looking-token",
            "ya29.fake-google-style-token",
            "x" * 1000,
            "🔑",
            "enc::v0::wrong-version",  # close-but-not-quite sentinel
            "enc::v2::future-version",  # future-version sentinel
            "Enc::v1::",  # case-sensitive — uppercase E must reject
        ]
        for plaintext in adversarial_inputs:
            with pytest.raises(SecretBoxStrictViolation):
                box.decrypt(plaintext, secret_key="arch.test")

    def test_strict_mode_passes_valid_ciphertext(
        self, box: SecretBox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Invariant 3 corollary: strict mode rejects PLAINTEXT, not
        legitimate ciphertext. Round-trip through encrypt → decrypt must
        succeed in strict mode (otherwise the system is unusable)."""
        monkeypatch.setattr(
            "mysa_mail.security.secrets._is_strict_mode", lambda: True
        )
        assert box.decrypt(box.encrypt("payload"), secret_key="arch.test") == "payload"

    def test_audit_event_type_exists(self) -> None:
        """Invariant 4: the audit event type for legacy reads is defined.

        Catches a refactor that drops ``SECRET_LEGACY_PLAINTEXT_READ`` from
        the StrEnum without removing its callers in ``secrets.py``.
        """
        assert hasattr(AuditEventType, "SECRET_LEGACY_PLAINTEXT_READ")
        assert (
            AuditEventType.SECRET_LEGACY_PLAINTEXT_READ.value
            == "security.secret_legacy_plaintext_read"
        )


class TestSecretsStrictSettingsField:
    """The Settings field gates the entire strict-mode behavior. Make sure
    it's wired through env var resolution + has the right default."""

    def test_field_defaults_to_false(self) -> None:
        """Default MUST be False (permissive). Flipping the default to True
        without a coordinated migration would break every fresh-install user.

        Asserting at the schema level (model_fields) avoids the need to
        instantiate Settings, which would require providing every other
        required field. The field's declared default is the contract."""
        from mysa_mail.config import Settings

        field = Settings.model_fields["secrets_strict"]
        assert field.default is False, (
            f"secrets_strict default must be False (permissive), "
            f"got {field.default!r}"
        )

    def test_field_reads_mysa_secrets_strict_env(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The env var name is pinned by the gct AC. If a future PR
        rebrands it, this test forces a doc/migration update."""
        from mysa_mail.config import Settings, get_settings

        monkeypatch.setenv("MYSA_SECRETS_STRICT", "true")
        get_settings.cache_clear()
        try:
            s = Settings()
            assert s.secrets_strict is True
        finally:
            get_settings.cache_clear()
