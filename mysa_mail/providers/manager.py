"""Provider Manager - Multi-Account Support.

Manages multiple email provider connections and provides:
- Account registration and storage
- Unified message retrieval across accounts
- Account switching
- Token management and refresh
"""

import asyncio
import json
import sqlite3
import uuid
from datetime import datetime, UTC
from pathlib import Path
from typing import Any

from mysa_mail.providers.base import (
    BaseProvider,
    EmailProvider,
    ProviderType,
    ProviderConfig,
    UnifiedMessage,
    UnifiedFolder,
)
from mysa_mail.providers.microsoft import MicrosoftProvider
from mysa_mail.providers.google import GoogleProvider
from mysa_mail.providers.apple import AppleProvider
from mysa_mail.security.secrets import SecretBox, get_default_box
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

# Credential columns that must be encrypted at rest.
# Centralized so the migration, write path, and read path all agree.
# See AC-P3-13/14 in GATE_CRITERIA.md.
_ENCRYPTED_COLUMNS: tuple[str, ...] = ("access_token", "refresh_token", "password")


class ProviderManager:
    """
    Manages multiple email provider connections.
    
    Features:
    - Register and store account credentials
    - Create provider instances on demand
    - Aggregate messages from all accounts
    - Handle authentication refresh
    """
    
    def __init__(self, db_path: Path | None = None, secret_box: SecretBox | None = None):
        """
        Initialize provider manager.
        
        Args:
            db_path: Path to accounts database
            secret_box: Optional SecretBox for encrypting tokens at rest.
                If None, uses the process-wide default (lazy-resolved on
                first call into encrypt/decrypt). Tests inject a fixture.
        """
        if db_path is None:
            db_path = Path.home() / ".mysa_mail" / "accounts.db"
        
        self.db_path = db_path
        self._providers: dict[str, BaseProvider] = {}  # account_id -> provider
        self._default_account: str | None = None
        self._initialized = False
        self._secret_box_override = secret_box

    @property
    def _secret_box(self) -> SecretBox:
        """Lazy SecretBox accessor — won't touch disk until first call."""
        return self._secret_box_override or get_default_box()

    def _encrypt(self, value: str | None) -> str | None:
        """Encrypt a credential field. Idempotent — already-encrypted passes through."""
        return self._secret_box.encrypt(value)

    def _decrypt(self, value: str | None, *, column: str) -> str | None:
        """Decrypt a credential field.

        Per Personal-Assistant-gct AC, every decrypt call passes a
        ``column``-derived ``secret_key`` so the observability layer
        (WARN log + ``SECRET_LEGACY_PLAINTEXT_READ`` audit + counter)
        can identify what's being read. The actual plaintext value is
        never serialized to the audit payload.

        Behavior depends on ``Settings.secrets_strict``:
          * False (default): legacy plaintext flows through, WARN+audit fire
            once per column per process.
          * True: legacy plaintext raises ``SecretBoxStrictViolation``.
        """
        return self._secret_box.decrypt(value, secret_key=f"accounts.{column}")
    
    async def _ensure_initialized(self) -> None:
        """Ensure database is initialized."""
        if self._initialized:
            return
        
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        def init_db() -> None:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS accounts (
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
                """)
                conn.commit()
        
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, init_db)

        # AC-P3-13: in-place encrypt any plaintext rows that pre-date the
        # migration. Idempotent — re-running on an already-encrypted DB is a
        # no-op because SecretBox.encrypt detects the sentinel prefix.
        await loop.run_in_executor(None, self._migrate_plaintext_tokens)

        self._initialized = True
        logger.info("Provider manager initialized")

    def _migrate_plaintext_tokens(self) -> None:
        """Encrypt any plaintext credential rows in `accounts`.

        Idempotent migration. Runs on every `_ensure_initialized` because it
        is cheap (one SELECT + zero-or-N UPDATEs) and guards against the
        case where a user manually pasted plaintext into the DB.

        Closes GATE_CRITERIA AC-P3-13. See SECURITY_BASELINE.md for the
        accompanying audit trail entry.
        """
        rewritten = 0
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                f"SELECT id, {', '.join(_ENCRYPTED_COLUMNS)} FROM accounts"
            )
            updates: list[tuple[str, dict[str, str | None]]] = []
            for row in cursor:
                changed: dict[str, str | None] = {}
                for col in _ENCRYPTED_COLUMNS:
                    raw = row[col]
                    if raw is None or SecretBox.is_encrypted(raw):
                        continue
                    changed[col] = self._encrypt(raw)
                if changed:
                    updates.append((row["id"], changed))

            for account_id, changed in updates:
                set_clause = ", ".join(f"{col} = ?" for col in changed)
                params = list(changed.values()) + [account_id]
                conn.execute(
                    f"UPDATE accounts SET {set_clause} WHERE id = ?",
                    params,
                )
                rewritten += 1
            conn.commit()

        if rewritten:
            logger.info(
                "Encrypted plaintext credential rows in-place",
                rows=rewritten,
                columns=list(_ENCRYPTED_COLUMNS),
            )
    
    def _create_provider(self, config: ProviderConfig) -> BaseProvider:
        """Create provider instance from config."""
        if config.provider_type == ProviderType.MICROSOFT:
            return MicrosoftProvider(config)
        elif config.provider_type == ProviderType.GOOGLE:
            return GoogleProvider(config)
        elif config.provider_type == ProviderType.APPLE:
            return AppleProvider(config)
        else:
            raise ValueError(f"Unknown provider type: {config.provider_type}")
    
    # =========================================================================
    # Account Management
    # =========================================================================
    
    async def register_account(
        self,
        provider_type: ProviderType,
        email: str,
        display_name: str | None = None,
        access_token: str | None = None,
        refresh_token: str | None = None,
        imap_host: str | None = None,
        imap_port: int | None = None,
        smtp_host: str | None = None,
        smtp_port: int | None = None,
        username: str | None = None,
        password: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> str:
        """
        Register a new email account.
        
        Args:
            provider_type: Type of email provider
            email: Email address
            display_name: Display name for the account
            access_token: OAuth access token (Microsoft/Google)
            refresh_token: OAuth refresh token
            imap_host: IMAP server (Apple/generic)
            imap_port: IMAP port
            smtp_host: SMTP server
            smtp_port: SMTP port
            username: IMAP username
            password: IMAP password (app-specific)
            extra: Provider-specific extra data
        
        Returns:
            Account ID
        """
        await self._ensure_initialized()
        
        account_id = str(uuid.uuid4())
        now = datetime.now(UTC).isoformat()
        
        def insert_account() -> bool:
            with sqlite3.connect(self.db_path) as conn:
                # Check if this is the first account
                cursor = conn.execute("SELECT COUNT(*) FROM accounts")
                row = cursor.fetchone()
                is_first = row[0] == 0 if row else True
                
                conn.execute(
                    """
                    INSERT INTO accounts (
                        id, email, display_name, provider_type, is_default,
                        access_token, refresh_token, token_expires_at,
                        imap_host, imap_port, smtp_host, smtp_port,
                        username, password, extra,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        account_id,
                        email,
                        display_name,
                        provider_type.value,
                        1 if is_first else 0,
                        # AC-P3-13: encrypt credentials before INSERT.
                        self._encrypt(access_token),
                        self._encrypt(refresh_token),
                        None,
                        imap_host,
                        imap_port,
                        smtp_host,
                        smtp_port,
                        username,
                        self._encrypt(password),
                        json.dumps(extra) if extra else None,
                        now,
                        now,
                    ),
                )
                conn.commit()
                return is_first
        
        loop = asyncio.get_event_loop()
        is_first = await loop.run_in_executor(None, insert_account)
        
        logger.info(
            "Registered account",
            account_id=account_id,
            provider=provider_type.value,
            email=email,
        )
        
        if is_first:
            self._default_account = account_id
        
        return account_id
    
    async def remove_account(self, account_id: str) -> bool:
        """
        Remove an account.
        
        Args:
            account_id: Account to remove
        
        Returns:
            True if removed
        """
        await self._ensure_initialized()
        
        # Close provider if active
        if account_id in self._providers:
            await self._providers[account_id].close()
            del self._providers[account_id]
        
        def delete_account() -> None:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
                conn.commit()
        
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, delete_account)
        
        if self._default_account == account_id:
            self._default_account = None
            # Set new default
            accounts = await self.list_accounts()
            if accounts:
                await self.set_default_account(accounts[0]["id"])
        
        logger.info("Removed account", account_id=account_id)
        return True
    
    async def list_accounts(self) -> list[dict[str, Any]]:
        """
        List all registered accounts.
        
        Returns:
            List of account info dicts
        """
        await self._ensure_initialized()
        
        def get_accounts() -> list[dict[str, Any]]:
            results = []
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute(
                    "SELECT id, email, display_name, provider_type, is_default FROM accounts"
                )
                for row in cursor:
                    results.append({
                        "id": row["id"],
                        "email": row["email"],
                        "displayName": row["display_name"],
                        "providerType": row["provider_type"],
                        "isDefault": bool(row["is_default"]),
                    })
            return results
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, get_accounts)
    
    async def set_default_account(self, account_id: str) -> None:
        """
        Set the default account.
        
        Args:
            account_id: Account to set as default
        """
        await self._ensure_initialized()
        
        def set_default() -> None:
            with sqlite3.connect(self.db_path) as conn:
                # Clear existing default
                conn.execute("UPDATE accounts SET is_default = 0")
                # Set new default
                conn.execute(
                    "UPDATE accounts SET is_default = 1 WHERE id = ?",
                    (account_id,),
                )
                conn.commit()
        
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, set_default)
        
        self._default_account = account_id
        logger.info("Set default account", account_id=account_id)
    
    async def update_tokens(
        self,
        account_id: str,
        access_token: str,
        refresh_token: str | None = None,
        expires_at: datetime | None = None,
    ) -> None:
        """
        Update OAuth tokens for an account.
        
        Args:
            account_id: Account ID
            access_token: New access token
            refresh_token: New refresh token (optional)
            expires_at: Token expiry time (optional)
        """
        await self._ensure_initialized()
        
        now = datetime.now(UTC).isoformat()
        
        def update_db() -> None:
            with sqlite3.connect(self.db_path) as conn:
                # AC-P3-13: encrypt before UPDATE.
                if refresh_token:
                    conn.execute(
                        """
                        UPDATE accounts 
                        SET access_token = ?, refresh_token = ?, 
                            token_expires_at = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            self._encrypt(access_token),
                            self._encrypt(refresh_token),
                            expires_at.isoformat() if expires_at else None,
                            now,
                            account_id,
                        ),
                    )
                else:
                    conn.execute(
                        """
                        UPDATE accounts 
                        SET access_token = ?, token_expires_at = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            self._encrypt(access_token),
                            expires_at.isoformat() if expires_at else None,
                            now,
                            account_id,
                        ),
                    )
                conn.commit()
        
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, update_db)
        
        # Update cached provider if exists
        if account_id in self._providers:
            self._providers[account_id]._config.access_token = access_token
            if refresh_token:
                self._providers[account_id]._config.refresh_token = refresh_token
    
    # =========================================================================
    # Provider Access
    # =========================================================================
    
    async def get_provider(self, account_id: str | None = None) -> BaseProvider:
        """
        Get provider for an account.
        
        Args:
            account_id: Account ID (uses default if None)
        
        Returns:
            Provider instance
        """
        await self._ensure_initialized()
        
        # Use default if not specified
        if account_id is None:
            if self._default_account:
                account_id = self._default_account
            else:
                # Get default from database
                def get_default() -> str | None:
                    with sqlite3.connect(self.db_path) as conn:
                        cursor = conn.execute(
                            "SELECT id FROM accounts WHERE is_default = 1 LIMIT 1"
                        )
                        row = cursor.fetchone()
                        return row[0] if row else None
                
                loop = asyncio.get_event_loop()
                account_id = await loop.run_in_executor(None, get_default)
                if account_id:
                    self._default_account = account_id
                else:
                    raise ValueError("No default account configured")
        
        # Return cached provider
        if account_id in self._providers:
            return self._providers[account_id]
        
        # Load account config
        def load_account() -> dict[str, Any] | None:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute(
                    "SELECT * FROM accounts WHERE id = ?",
                    (account_id,),
                )
                row = cursor.fetchone()
                return dict(row) if row else None
        
        loop = asyncio.get_event_loop()
        row = await loop.run_in_executor(None, load_account)
        
        if not row:
            raise ValueError(f"Account not found: {account_id}")
        
        # AC-P3-13: decrypt credentials on the way out. Idempotent — plaintext
        # rows (pre-migration) flow through unchanged so the system stays usable
        # even if a user copies a legacy DB into place.
        config = ProviderConfig(
            provider_type=ProviderType(row["provider_type"]),
            account_id=row["id"],
            email_address=row["email"],
            display_name=row["display_name"],
            access_token=self._decrypt(row["access_token"], column="access_token"),
            refresh_token=self._decrypt(row["refresh_token"], column="refresh_token"),
            imap_host=row["imap_host"],
            imap_port=row["imap_port"] or 993,
            smtp_host=row["smtp_host"],
            smtp_port=row["smtp_port"] or 587,
            username=row["username"],
            password=self._decrypt(row["password"], column="password"),
            extra=json.loads(row["extra"]) if row["extra"] else {},
        )
        
        # Create and authenticate provider
        provider = self._create_provider(config)
        await provider.authenticate()
        
        self._providers[account_id] = provider
        return provider
    
    async def get_all_providers(self) -> list[BaseProvider]:
        """
        Get providers for all registered accounts.
        
        Returns:
            List of provider instances
        """
        accounts = await self.list_accounts()
        providers = []
        
        for account in accounts:
            try:
                provider = await self.get_provider(account["id"])
                providers.append(provider)
            except Exception as e:
                logger.warning(
                    "Failed to get provider",
                    account_id=account["id"],
                    error=str(e),
                )
        
        return providers
    
    # =========================================================================
    # Unified Operations
    # =========================================================================
    
    async def get_unified_inbox(
        self,
        limit_per_account: int = 20,
    ) -> list[UnifiedMessage]:
        """
        Get inbox messages from all accounts, unified and sorted.
        
        Args:
            limit_per_account: Max messages per account
        
        Returns:
            Unified list of messages, sorted by date
        """
        all_messages = []
        providers = await self.get_all_providers()
        
        for provider in providers:
            try:
                messages = await provider.get_messages(limit=limit_per_account)
                all_messages.extend(messages)
            except Exception as e:
                logger.warning(
                    "Failed to get messages",
                    provider=provider.provider_type.value,
                    error=str(e),
                )
        
        # Sort by received date, newest first
        all_messages.sort(
            key=lambda m: m.received_at or datetime.min.replace(tzinfo=UTC),
            reverse=True,
        )
        
        return all_messages
    
    async def get_all_folders(self) -> dict[str, list[UnifiedFolder]]:
        """
        Get folders from all accounts.
        
        Returns:
            Dict mapping account_id to folder list
        """
        result = {}
        providers = await self.get_all_providers()
        
        for provider in providers:
            try:
                folders = await provider.get_folders()
                result[provider.config.account_id] = folders
            except Exception as e:
                logger.warning(
                    "Failed to get folders",
                    provider=provider.provider_type.value,
                    error=str(e),
                )
        
        return result
    
    async def search_all(
        self,
        query: str,
        limit_per_account: int = 20,
    ) -> list[UnifiedMessage]:
        """
        Search messages across all accounts.
        
        Args:
            query: Search query
            limit_per_account: Max results per account
        
        Returns:
            Unified list of matching messages
        """
        all_messages = []
        providers = await self.get_all_providers()
        
        for provider in providers:
            try:
                messages = await provider.search_messages(query, limit=limit_per_account)
                all_messages.extend(messages)
            except Exception as e:
                logger.warning(
                    "Search failed",
                    provider=provider.provider_type.value,
                    error=str(e),
                )
        
        # Sort by date
        all_messages.sort(
            key=lambda m: m.received_at or datetime.min.replace(tzinfo=UTC),
            reverse=True,
        )
        
        return all_messages
    
    # =========================================================================
    # Cleanup
    # =========================================================================
    
    async def close(self) -> None:
        """Close all provider connections."""
        for provider in self._providers.values():
            try:
                await provider.close()
            except Exception:
                pass
        self._providers.clear()
        logger.info("Closed all providers")
    
    async def __aenter__(self) -> "ProviderManager":
        await self._ensure_initialized()
        return self
    
    async def __aexit__(self, *args: object) -> None:
        await self.close()


# Global manager instance
_provider_manager: ProviderManager | None = None


def get_provider_manager() -> ProviderManager:
    """Get the global provider manager instance."""
    global _provider_manager
    if _provider_manager is None:
        _provider_manager = ProviderManager()
    return _provider_manager
