"""Authentication stub — Microsoft provider removed.

This module previously provided MSAL authentication for Microsoft Graph API.
It is retained as a minimal shim so that import sites don't break
immediately; call sites should migrate to ProviderManager-based auth.
"""

from functools import lru_cache

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class AuthService:
    """Stub auth service. Microsoft provider has been removed."""

    def is_authenticated(self) -> bool:
        """True when at least one account exists in ProviderManager."""
        try:
            from mysa_mail.providers import get_provider_manager

            mgr = get_provider_manager()
            # synchronous sqlite read — no async needed
            import sqlite3
            from pathlib import Path

            db_path = mgr.db_path
            if not Path(db_path).exists():
                return False
            with sqlite3.connect(db_path) as conn:
                cursor = conn.execute("SELECT COUNT(*) FROM accounts")
                row = cursor.fetchone()
                return row is not None and row[0] > 0
        except Exception:
            return False

    async def get_access_token(self) -> str:
        """Raise — Microsoft auth no longer available."""
        msg = "Microsoft auth removed. Use ProviderManager for Google/Apple accounts."
        raise RuntimeError(msg)

    def get_accounts(self) -> list[dict]:
        """Empty list — no MSAL accounts."""
        return []

    def logout(self) -> None:
        """No-op."""
        logger.info("AuthService.logout() is a no-op (Microsoft auth removed)")


@lru_cache
def get_auth_service() -> AuthService:
    """Return stub AuthService instance."""
    return AuthService()
