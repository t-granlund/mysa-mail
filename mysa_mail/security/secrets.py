"""Symmetric encryption for OAuth tokens + app-passwords at rest.

Closes gate caveat AC-P3-13/14: plaintext OAuth tokens and IMAP app-passwords
must not be persisted to `accounts.db`. Every credential field in the
`accounts` table is wrapped via `SecretBox.encrypt` before INSERT/UPDATE and
unwrapped via `SecretBox.decrypt` on read.

Design choices (deliberately small surface):

1. **Cipher:** `cryptography.fernet.Fernet` — AES-128-CBC + HMAC-SHA256, prefix
   versioned by upstream. Same primitive every secrets manager picks.

2. **Key source resolution order:**
   - `MYSA_SECRET_KEY` env var (base64 urlsafe Fernet key, 44 chars)
   - `~/.mysa_mail/secret.key` file (auto-generated on first use, chmod 0600)

   macOS Keychain / Linux Secret Service integration is intentionally *out of
   scope here* — see `HONKER_ARCHITECTURE_ADR.md` follow-ups for the keyring
   adapter. The file-based fallback is acceptable for single-user local-first
   deployment (which is the entire Mysa Mail threat model — no multi-tenant,
   no shared host).

3. **Sentinel prefix `enc::v1::`** lets `decrypt()` detect plaintext that
   slipped past a migration and either auto-encrypt-on-write or refuse.
   Idempotent migrations rely on this.

4. **YAGNI:** no per-account keys, no key rotation, no envelope encryption.
   Mysa Mail is single-user; one Fernet key per install is the right shape.

Test surface: `tests/unit/test_secrets.py`.
"""
from __future__ import annotations

import base64
import os
import stat
from pathlib import Path
from typing import Final

from cryptography.fernet import Fernet, InvalidToken

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

_SENTINEL: Final[str] = "enc::v1::"
_ENV_VAR: Final[str] = "MYSA_SECRET_KEY"
_DEFAULT_KEY_PATH: Final[Path] = Path.home() / ".mysa_mail" / "secret.key"


class SecretBoxError(RuntimeError):
    """Raised when secret material is unavailable or invalid."""


class SecretBox:
    """Encrypt/decrypt secrets with a single Fernet key.

    The class is deliberately tiny — it holds one Fernet instance and exposes
    two methods. Construction resolves a key from env or disk; tests can
    inject a known key via the `key` parameter.

    Idempotency is the guarantee that makes migrations safe: encrypting an
    already-encrypted ciphertext is a no-op (returns it unchanged); decrypting
    a plaintext (no sentinel) is a no-op (returns it unchanged). This lets
    `manager.py` always call encrypt-on-write and decrypt-on-read without
    branching on "is this row already migrated".
    """

    def __init__(self, key: bytes | None = None, key_path: Path | None = None):
        """Initialize a SecretBox.

        Args:
            key: Raw Fernet key (base64-urlsafe-encoded 32 bytes). If None,
                resolved from MYSA_SECRET_KEY env or disk.
            key_path: Override for the on-disk key file location. Useful for
                tests; production should let this default to ~/.mysa_mail/.
        """
        self._key_path = key_path or _DEFAULT_KEY_PATH
        resolved = key if key is not None else self._resolve_key()
        try:
            self._fernet = Fernet(resolved)
        except Exception as exc:  # noqa: BLE001 — re-raise as domain error
            raise SecretBoxError(
                f"Could not initialize Fernet from key material: {exc}. "
                f"If MYSA_SECRET_KEY is set, it must be a 44-char "
                f"urlsafe-base64 Fernet key."
            ) from exc

    # ------------------------------------------------------------------ key resolution

    def _resolve_key(self) -> bytes:
        """Resolve a Fernet key from env or generate-and-persist."""
        env_value = os.environ.get(_ENV_VAR)
        if env_value:
            logger.debug("SecretBox key sourced from env", env_var=_ENV_VAR)
            return env_value.encode("ascii")

        if self._key_path.exists():
            logger.debug("SecretBox key sourced from disk", path=str(self._key_path))
            return self._key_path.read_bytes().strip()

        # First-run: generate, write with 0600, return.
        self._key_path.parent.mkdir(parents=True, exist_ok=True)
        new_key = Fernet.generate_key()
        self._key_path.write_bytes(new_key)
        try:
            os.chmod(self._key_path, stat.S_IRUSR | stat.S_IWUSR)
        except OSError as exc:  # pragma: no cover — windows or weird FS
            logger.warning(
                "Could not set 0600 on secret key file",
                path=str(self._key_path),
                error=str(exc),
            )
        logger.info(
            "Generated new SecretBox key (first run)",
            path=str(self._key_path),
        )
        return new_key

    # ------------------------------------------------------------------ public API

    @staticmethod
    def is_encrypted(value: str | None) -> bool:
        """Cheap check: does this value carry our sentinel prefix?"""
        return bool(value) and value.startswith(_SENTINEL)

    def encrypt(self, plaintext: str | None) -> str | None:
        """Encrypt a plaintext secret.

        Returns None if input is None. Returns the input unchanged if it's
        already encrypted (idempotency: callers don't need to branch).
        Otherwise returns `enc::v1::<base64-fernet-token>`.
        """
        if plaintext is None:
            return None
        if self.is_encrypted(plaintext):
            return plaintext  # already ciphertext — idempotent no-op
        token = self._fernet.encrypt(plaintext.encode("utf-8"))
        return _SENTINEL + token.decode("ascii")

    def decrypt(self, ciphertext: str | None) -> str | None:
        """Decrypt a ciphertext.

        Returns None if input is None. Returns the input unchanged if it
        doesn't carry our sentinel (this is the migration-safety property —
        legacy plaintext flows through unmodified until rewritten).
        Otherwise strips the sentinel and decrypts.
        """
        if ciphertext is None:
            return None
        if not self.is_encrypted(ciphertext):
            return ciphertext  # plaintext passes through unchanged
        raw = ciphertext[len(_SENTINEL):].encode("ascii")
        try:
            return self._fernet.decrypt(raw).decode("utf-8")
        except InvalidToken as exc:
            raise SecretBoxError(
                "Ciphertext failed Fernet validation. Key mismatch? "
                f"(secret_key_path={self._key_path})"
            ) from exc


# Module-level singleton — initialized lazily so importing this module
# doesn't read the filesystem until something actually needs to encrypt.
_default_box: SecretBox | None = None


def get_default_box() -> SecretBox:
    """Lazy singleton accessor for the process-wide SecretBox."""
    global _default_box
    if _default_box is None:
        _default_box = SecretBox()
    return _default_box


def reset_default_box_for_tests() -> None:
    """Test helper: drop the cached singleton so a fresh box reloads."""
    global _default_box
    _default_box = None
