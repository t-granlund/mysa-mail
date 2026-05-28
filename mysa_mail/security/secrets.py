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

3. **Sentinel prefix `enc::v1::`** marks ciphertext. ``encrypt()`` always emits
   it (asserted by ``test_encrypt_always_emits_sentinel``). ``decrypt()``
   uses it to distinguish ciphertext from legacy plaintext.

   Collision note: if a legacy plaintext happens to begin with the exact
   prefix ``enc::v1::``, ``decrypt()`` will route it through Fernet and the
   call will fail loudly with ``SecretBoxError``. That's an acceptable
   failure mode — the prefix is implausible as legitimate plaintext.

4. **Strict / permissive mode (round-3 caveat C-R3-4, Personal-Assistant-gct):**
   ``decrypt()`` honors ``Settings.secrets_strict``:

   * **strict=False (default, migration window):** legacy plaintext flows
     through unchanged. Each read emits a ``WARN`` log, a
     ``SECRET_LEGACY_PLAINTEXT_READ`` audit event, and increments a counter
     — but only **once per process per secret_key** (dedup, so hot paths
     don't blow out log volume). The counter
     (``mysa_secrets_legacy_plaintext_reads_total``) is the rollout signal:
     watch it drop to zero, then flip strict on.

   * **strict=True (post-migration, recommended for prod):** any
     non-sentinel value raises ``SecretBoxStrictViolation`` (subclass of
     ``SecretBoxError``). No silent passthrough, no leniency.

   The audit payload deliberately contains **no plaintext, no hash, no
   prefix, no length** — only the caller-site, the lookup ``secret_key``,
   and the expected sentinel constant. This is enforced by
   ``test_secretbox_audit_payload_excludes_plaintext``.

5. **YAGNI:** no per-account keys, no key rotation, no envelope encryption.
   Mysa Mail is single-user; one Fernet key per install is the right shape.

Test surface: ``tests/unit/test_secrets.py`` + ``tests/architecture/test_secretbox_strict.py``.
"""
from __future__ import annotations

import asyncio
import os
import stat
import sys
from pathlib import Path
from typing import Final

from cryptography.fernet import Fernet, InvalidToken

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

_SENTINEL: Final[str] = "enc::v1::"
_ENV_VAR: Final[str] = "MYSA_SECRET_KEY"
_DEFAULT_KEY_PATH: Final[Path] = Path.home() / ".mysa_mail" / "secret.key"

# ── Observability state (module-level, process-wide) ───────────────────────
# Per-key dedup set — ensures the WARN + audit are emitted at most once per
# secret_key per process. Hot read paths (e.g. token validation on every
# request) would otherwise produce thousands of identical log lines.
_legacy_plaintext_seen: set[str] = set()

# Counter map for the metric `mysa_secrets_legacy_plaintext_reads_total`.
# Keyed by caller_module (the StrEnum-equivalent of a Prometheus label set
# we can switch to a real client when one lands). Incremented on *every*
# legacy read — that's where the volume signal lives, the WARN+audit only
# fire once per (process, secret_key).
_legacy_plaintext_reads: dict[str, int] = {}


class SecretBoxError(RuntimeError):
    """Raised when secret material is unavailable or invalid."""


class SecretBoxStrictViolation(SecretBoxError):
    """Raised by ``decrypt()`` in strict mode on any non-sentinel value.

    Inherits from ``SecretBoxError`` so existing ``except SecretBoxError``
    callers keep working; new code can ``except SecretBoxStrictViolation``
    to handle the migration-violation case specifically.
    """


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
        Otherwise returns ``enc::v1::<base64-fernet-token>``.

        **Invariant** (asserted by ``test_encrypt_always_emits_sentinel``):
        any non-None, non-already-encrypted input produces output that
        starts with the ``enc::v1::`` sentinel. The strict-mode reader
        depends on this — if encrypt ever skipped the sentinel, strict
        decrypt would reject its own ciphertext.
        """
        if plaintext is None:
            return None
        if self.is_encrypted(plaintext):
            return plaintext  # already ciphertext — idempotent no-op
        token = self._fernet.encrypt(plaintext.encode("utf-8"))
        return _SENTINEL + token.decode("ascii")

    def decrypt(
        self,
        ciphertext: str | None,
        *,
        secret_key: str | None = None,
    ) -> str | None:
        """Decrypt a ciphertext, or handle legacy plaintext per the strict flag.

        Args:
            ciphertext: The stored value to decrypt. None passes through as None.
            secret_key: Caller-supplied lookup key identifying *what* is being
                decrypted (e.g. ``"oauth.access_token"``). Used purely for
                observability — the WARN/audit/counter use this to identify
                the column / call site. The plaintext value is NEVER serialized
                into the audit payload. Defaults to ``"<unknown>"``.

        Returns:
            * ``None`` if ``ciphertext`` is None.
            * The decoded plaintext if ``ciphertext`` carries the sentinel.
            * The ``ciphertext`` unchanged if it lacks the sentinel and strict
              mode is OFF (with WARN + audit + counter as side effects).

        Raises:
            SecretBoxStrictViolation: If strict mode is ON and the value
                lacks the sentinel. Subclass of ``SecretBoxError``.
            SecretBoxError: If the value carries the sentinel but fails
                Fernet validation (key mismatch or tampering).
        """
        if ciphertext is None:
            return None
        if not self.is_encrypted(ciphertext):
            # Legacy plaintext: strict mode rejects, permissive mode warns.
            key_label = secret_key or "<unknown>"
            if _is_strict_mode():
                # Fail loud — no leniency once flipped on.
                raise SecretBoxStrictViolation(
                    f"strict mode rejected non-sentinel value for "
                    f"secret_key={key_label!r} (expected prefix={_SENTINEL!r}). "
                    f"This row is unencrypted; re-run encryption migration "
                    f"before re-enabling strict mode."
                )
            _record_legacy_plaintext_read(key_label)
            return ciphertext
        raw = ciphertext[len(_SENTINEL):].encode("ascii")
        try:
            return self._fernet.decrypt(raw).decode("utf-8")
        except InvalidToken as exc:
            raise SecretBoxError(
                "Ciphertext failed Fernet validation. Key mismatch? "
                f"(secret_key_path={self._key_path})"
            ) from exc


# ── Observability helpers ──────────────────────────────────────────────────


def _is_strict_mode() -> bool:
    """Lazily read ``Settings.secrets_strict``.

    Lazy because ``mysa_mail.security.secrets`` is imported VERY early in the
    process lifecycle and a top-level ``from mysa_mail.config import
    get_settings`` could create an import cycle. By deferring to call time
    we side-step that risk and also pick up any test-time monkeypatches of
    the env var.
    """
    try:
        from mysa_mail.config import get_settings

        return bool(get_settings().secrets_strict)
    except Exception:
        # If config is unavailable for any reason (e.g. running outside the
        # FastAPI process, a broken .env), default to permissive — refusing
        # to start is worse than emitting WARN lines.
        return False


def _derive_caller() -> str:
    """Walk the call stack back past secrets.py internals to find the call site.

    Returns ``"<module>:<function>"`` or ``"<unknown>"`` if we can't unwind.
    Used purely for the audit event — never serializes any frame locals
    (which could contain plaintext secrets).
    """
    try:
        frame = sys._getframe(1)  # noqa: SLF001 — purpose-built use
        # Walk back past internal frames (this module + Python internals).
        while frame is not None:
            mod = frame.f_globals.get("__name__", "")
            if not mod.startswith("mysa_mail.security.secrets"):
                func = frame.f_code.co_name
                return f"{mod}:{func}"
            frame = frame.f_back
    except Exception:
        pass
    return "<unknown>"


def _record_legacy_plaintext_read(secret_key: str) -> None:
    """Record a legacy-plaintext read: counter (always) + WARN/audit (once per key).

    Per the planning-agent-blessed AC for Personal-Assistant-gct:

    * **Counter** increments on EVERY read — that's the volume signal.
    * **WARN log + audit event** fire ONCE per (process, secret_key) —
      bounded by the module-level ``_legacy_plaintext_seen`` set, so a hot
      read path can't blow out log volume.

    The audit event schema is pinned in ``AuditEventType.SECRET_LEGACY_PLAINTEXT_READ``
    and asserts no-value-leak (no plaintext, hash, prefix, or length in payload).
    """
    caller = _derive_caller()
    # Counter label = caller_module (without :function suffix, keeps cardinality bounded).
    counter_label = caller.split(":", 1)[0]
    _legacy_plaintext_reads[counter_label] = (
        _legacy_plaintext_reads.get(counter_label, 0) + 1
    )

    # Dedup: only emit the WARN + audit on first sight per key.
    if secret_key in _legacy_plaintext_seen:
        return
    _legacy_plaintext_seen.add(secret_key)

    logger.warning(
        "Legacy plaintext secret read in permissive mode — re-run migration "
        "and flip MYSA_SECRETS_STRICT=1 once mysa_secrets_legacy_plaintext_reads_total "
        "counter drops to 0",
        secret_key=secret_key,
        caller=caller,
        sentinel_expected=_SENTINEL,
    )

    # Fire-and-forget the async audit event if an event loop is running.
    # Sync contexts (CLI tools, migration scripts) get the WARN+counter
    # but no DB-level audit — acceptable since those callers are visible
    # in the logs anyway.
    try:
        from mysa_mail.security.audit import AuditEventType, get_audit_logger

        # NOTE: payload schema is pinned by ticket AC. Adding fields here
        # without updating the audit-no-leak test would silently expand the
        # disclosure surface. If you add a field, add an assertion.
        details = {
            "caller": caller,
            "secret_key": secret_key,
            "sentinel_expected": _SENTINEL,
        }
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return  # no loop → skip DB audit, WARN already emitted
        loop.create_task(
            get_audit_logger().log_event(
                AuditEventType.SECRET_LEGACY_PLAINTEXT_READ,
                action="legacy plaintext read in permissive mode",
                details=details,
                success=True,  # not an error — just an observed migration tail
            )
        )
    except Exception as exc:  # noqa: BLE001 — audit must never break decrypt
        logger.debug("audit emission for legacy plaintext read failed", error=str(exc))


def get_legacy_plaintext_read_count(caller_module: str | None = None) -> int:
    """Read the ``mysa_secrets_legacy_plaintext_reads_total`` counter.

    Args:
        caller_module: If provided, return the count for that module only.
            If None, return the sum across all modules.

    This is the public accessor that a future ``/metrics`` endpoint (or a
    Prometheus client integration) would expose. For now it's also what
    tests assert against, and what an operator can curl pre-flight.
    """
    if caller_module is not None:
        return _legacy_plaintext_reads.get(caller_module, 0)
    return sum(_legacy_plaintext_reads.values())


def reset_observability_for_tests() -> None:
    """Test helper: clear the dedup set + counter so tests start clean."""
    _legacy_plaintext_seen.clear()
    _legacy_plaintext_reads.clear()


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
