"""End-to-end tests for credential encryption in ProviderManager.

Closes GATE_CRITERIA AC-P3-13 (no plaintext credentials persisted) and
AC-P3-14 (idempotent migration of legacy plaintext rows).

Strategy:
    - Use a tmp accounts.db so we never touch ~/.mysa_mail/
    - Inject a SecretBox with a known key (no disk I/O for keys)
    - Assert raw sqlite reads show ciphertext, not plaintext
    - Assert the manager's high-level API still hands back plaintext
    - Assert the migration is idempotent
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from mysa_mail.providers.base import ProviderType
from mysa_mail.providers.manager import ProviderManager, _ENCRYPTED_COLUMNS
from mysa_mail.security.secrets import SecretBox


@pytest.fixture
def known_box() -> SecretBox:
    """SecretBox with a stable in-memory key — no disk reads."""
    return SecretBox(key=Fernet.generate_key())


@pytest.fixture
def manager(tmp_path: Path, known_box: SecretBox) -> ProviderManager:
    return ProviderManager(db_path=tmp_path / "accounts.db", secret_box=known_box)


def _raw_select(db_path: Path, account_id: str) -> dict[str, str | None]:
    """Bypass the manager — talk to sqlite directly to see what's persisted."""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            f"SELECT {', '.join(_ENCRYPTED_COLUMNS)} FROM accounts WHERE id = ?",
            (account_id,),
        )
        row = cursor.fetchone()
    assert row is not None, f"account {account_id} not found in {db_path}"
    return {col: row[col] for col in _ENCRYPTED_COLUMNS}


# ---------------------------------------------------------------- write path


@pytest.mark.asyncio
async def test_oauth_tokens_are_encrypted_on_register(
    manager: ProviderManager, known_box: SecretBox
) -> None:
    """AC-P3-13: access_token + refresh_token must be ciphertext in the DB."""
    account_id = await manager.register_account(
        provider_type=ProviderType.MICROSOFT,
        email="alice@example.com",
        access_token="ya29.PLAINTEXT-access-token",
        refresh_token="1//refresh-PLAINTEXT",
    )

    raw = _raw_select(manager.db_path, account_id)
    assert raw["access_token"] is not None
    assert raw["refresh_token"] is not None
    # The raw bytes in the DB must NOT contain the plaintext.
    assert "PLAINTEXT" not in raw["access_token"]
    assert "PLAINTEXT" not in raw["refresh_token"]
    # And they must carry our sentinel prefix.
    assert SecretBox.is_encrypted(raw["access_token"])
    assert SecretBox.is_encrypted(raw["refresh_token"])
    # And decrypt back to the original.
    assert known_box.decrypt(raw["access_token"]) == "ya29.PLAINTEXT-access-token"
    assert known_box.decrypt(raw["refresh_token"]) == "1//refresh-PLAINTEXT"


@pytest.mark.asyncio
async def test_apple_imap_password_is_encrypted(
    manager: ProviderManager, known_box: SecretBox
) -> None:
    """IMAP app-passwords (Apple) live in `password`; same protection applies."""
    account_id = await manager.register_account(
        provider_type=ProviderType.APPLE,
        email="bob@icloud.com",
        username="bob@icloud.com",
        password="abcd-efgh-ijkl-PLAINTEXT",
        imap_host="imap.mail.me.com",
    )
    raw = _raw_select(manager.db_path, account_id)
    assert raw["password"] is not None
    assert "PLAINTEXT" not in raw["password"]
    assert SecretBox.is_encrypted(raw["password"])


@pytest.mark.asyncio
async def test_update_tokens_re_encrypts(
    manager: ProviderManager, known_box: SecretBox
) -> None:
    """Token refresh path must also encrypt — not just initial register."""
    account_id = await manager.register_account(
        provider_type=ProviderType.GOOGLE,
        email="carol@gmail.com",
        access_token="old-access",
        refresh_token="old-refresh",
    )
    await manager.update_tokens(
        account_id,
        access_token="new-access-PLAINTEXT",
        refresh_token="new-refresh-PLAINTEXT",
    )
    raw = _raw_select(manager.db_path, account_id)
    assert "PLAINTEXT" not in (raw["access_token"] or "")
    assert "PLAINTEXT" not in (raw["refresh_token"] or "")
    assert known_box.decrypt(raw["access_token"]) == "new-access-PLAINTEXT"
    assert known_box.decrypt(raw["refresh_token"]) == "new-refresh-PLAINTEXT"


# ---------------------------------------------------------------- migration (AC-P3-14)


@pytest.mark.asyncio
async def test_migration_encrypts_pre_existing_plaintext_rows(
    tmp_path: Path, known_box: SecretBox
) -> None:
    """AC-P3-14: a DB with legacy plaintext rows must be migrated on first init.

    Simulates a user upgrading from a pre-encryption build.
    """
    db_path = tmp_path / "accounts.db"
    # Hand-craft a DB with plaintext (skip the manager entirely).
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE accounts (
                id TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                display_name TEXT,
                provider_type TEXT NOT NULL,
                is_default INTEGER DEFAULT 0,
                access_token TEXT,
                refresh_token TEXT,
                token_expires_at TEXT,
                imap_host TEXT,
                imap_port INTEGER,
                smtp_host TEXT,
                smtp_port INTEGER,
                username TEXT,
                password TEXT,
                extra TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            INSERT INTO accounts (
                id, email, provider_type, is_default,
                access_token, refresh_token, password,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "legacy-id",
                "legacy@example.com",
                "microsoft",
                1,
                "PLAINTEXT-access",
                "PLAINTEXT-refresh",
                "PLAINTEXT-password",
                "2024-01-01T00:00:00+00:00",
                "2024-01-01T00:00:00+00:00",
            ),
        )
        conn.commit()

    # Now init the manager — the migration should fire automatically.
    mgr = ProviderManager(db_path=db_path, secret_box=known_box)
    await mgr._ensure_initialized()

    raw = _raw_select(db_path, "legacy-id")
    for col in _ENCRYPTED_COLUMNS:
        value = raw[col]
        assert value is not None, f"{col} unexpectedly null after migration"
        assert "PLAINTEXT" not in value, f"{col} still contains plaintext after migration"
        assert SecretBox.is_encrypted(value), f"{col} missing sentinel"


@pytest.mark.asyncio
async def test_migration_is_idempotent(
    manager: ProviderManager, known_box: SecretBox
) -> None:
    """Running the migration twice must not double-encrypt."""
    await manager.register_account(
        provider_type=ProviderType.MICROSOFT,
        email="dee@example.com",
        access_token="initial-token",
    )
    # Snapshot what's in the DB after first init.
    rows_after_first = {}
    with sqlite3.connect(manager.db_path) as conn:
        conn.row_factory = sqlite3.Row
        for row in conn.execute("SELECT id, access_token FROM accounts"):
            rows_after_first[row["id"]] = row["access_token"]

    # Run the migration explicitly a second time.
    manager._migrate_plaintext_tokens()

    # And a third time, for sport.
    manager._migrate_plaintext_tokens()

    with sqlite3.connect(manager.db_path) as conn:
        conn.row_factory = sqlite3.Row
        for row in conn.execute("SELECT id, access_token FROM accounts"):
            assert (
                row["access_token"] == rows_after_first[row["id"]]
            ), "migration was not idempotent — ciphertext changed across runs"


# ---------------------------------------------------------------- list_accounts is safe


@pytest.mark.asyncio
async def test_list_accounts_does_not_expose_tokens(
    manager: ProviderManager,
) -> None:
    """list_accounts() must not return token columns — it never has.

    This is a guard against a future regression where someone helpfully
    adds `access_token` to the SELECT.
    """
    await manager.register_account(
        provider_type=ProviderType.MICROSOFT,
        email="eve@example.com",
        access_token="leaked?",
    )
    accounts = await manager.list_accounts()
    assert len(accounts) == 1
    account = accounts[0]
    # The public surface should expose id/email/displayName/providerType/isDefault.
    forbidden = {"access_token", "refresh_token", "password", "accessToken", "refreshToken"}
    leaked = set(account.keys()) & forbidden
    assert not leaked, f"list_accounts leaked credential fields: {leaked}"
