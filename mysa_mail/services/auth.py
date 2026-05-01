"""MSAL authentication service for Microsoft Graph API.

This module provides authentication using Microsoft Authentication Library (MSAL),
supporting both interactive device code flow for CLI usage and confidential
client flow for service/daemon scenarios.

Example:
    >>> from mysa_mail.services.auth import get_auth_service
    >>> auth = get_auth_service()
    >>> token = await auth.get_access_token()
    >>> print(f"Authenticated: {token[:20]}...")
"""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

import msal

from mysa_mail.config import Settings, get_settings
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


@runtime_checkable
class TokenProvider(Protocol):
    """Protocol for token providers."""

    async def get_access_token(self) -> str:
        """Get a valid access token."""
        ...

    def is_authenticated(self) -> bool:
        """Check if currently authenticated."""
        ...


class TokenCache:
    """Persistent token cache using file storage.

    Stores MSAL tokens to disk for persistence across sessions.
    Tokens are stored in the user's home directory with secure permissions.

    Security features:
    - Atomic file writes to prevent TOCTOU vulnerabilities
    - Restrictive permissions (0o600 for file, 0o700 for directory)
    - Secure temporary file handling

    Attributes:
        cache_path: Path to the cache file.
        _cache: Internal MSAL SerializableTokenCache.
    """

    def __init__(self, cache_path: Path) -> None:
        """Initialize token cache.

        Args:
            cache_path: Path to the cache file.
        """
        self.cache_path = cache_path
        self._cache = msal.SerializableTokenCache()
        self._ensure_secure_directory()
        self._load_cache()

    def _ensure_secure_directory(self) -> None:
        """Ensure cache directory exists with secure permissions."""
        cache_dir = self.cache_path.parent
        if not cache_dir.exists():
            # Create directory with restrictive permissions (owner only)
            cache_dir.mkdir(parents=True, mode=0o700, exist_ok=True)
        else:
            # Ensure existing directory has correct permissions
            try:
                cache_dir.chmod(0o700)
            except OSError as e:
                logger.warning(
                    "Could not set directory permissions",
                    path=str(cache_dir),
                    error=str(e),
                )

    def _load_cache(self) -> None:
        """Load cache from disk if exists."""
        if self.cache_path.exists():
            try:
                self._cache.deserialize(self.cache_path.read_text())
                logger.debug("Loaded token cache", path=str(self.cache_path))
            except (json.JSONDecodeError, OSError) as e:
                logger.warning("Failed to load token cache", error=str(e))

    def save(self) -> None:
        """Save cache to disk securely using atomic write.

        Uses a temporary file with secure permissions to prevent TOCTOU
        (time-of-check to time-of-use) vulnerabilities. The file is written
        with restrictive permissions before any content is added.
        """
        import os
        import stat
        import tempfile

        try:
            self._ensure_secure_directory()

            # Serialize cache content
            cache_content = self._cache.serialize()

            # Create secure temporary file in the same directory for atomic rename
            # Using the same directory ensures we stay on the same filesystem
            fd, tmp_path = tempfile.mkstemp(
                dir=self.cache_path.parent,
                prefix=".token_cache_",
                suffix=".tmp",
            )

            try:
                # Set restrictive permissions BEFORE writing any content
                # This prevents any window where the file exists with weak permissions
                os.fchmod(fd, stat.S_IRUSR | stat.S_IWUSR)  # 0o600

                # Write content to the secure file descriptor
                os.write(fd, cache_content.encode("utf-8"))
                os.fsync(fd)  # Ensure content is flushed to disk
            finally:
                os.close(fd)

            # Atomic rename (this is atomic on POSIX systems within same filesystem)
            tmp_path_obj = Path(tmp_path)
            tmp_path_obj.rename(self.cache_path)

            logger.debug("Saved token cache securely", path=str(self.cache_path))

        except OSError as e:
            logger.warning("Failed to save token cache", error=str(e))
            # Clean up temp file if it exists
            try:
                if "tmp_path" in locals():
                    Path(tmp_path).unlink(missing_ok=True)
            except OSError:
                pass

    @property
    def cache(self) -> msal.SerializableTokenCache:
        """Get the underlying MSAL cache."""
        return self._cache

    def clear(self) -> None:
        """Clear all cached tokens."""
        self._cache = msal.SerializableTokenCache()
        if self.cache_path.exists():
            self.cache_path.unlink()
        logger.info("Cleared token cache")


class AuthService:
    """MSAL authentication service.

    Provides authentication for Microsoft Graph API using either
    device code flow (interactive) or confidential client flow (service).

    Attributes:
        settings: Application settings.
        _token_cache: Persistent token cache.
        _app: MSAL application instance.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        """Initialize authentication service.

        Args:
            settings: Application settings. Uses default if not provided.
        """
        self.settings = settings or get_settings()
        self._token_cache = TokenCache(self.settings.token_cache_path)
        self._app: msal.PublicClientApplication | msal.ConfidentialClientApplication | None = None
        self._initialize_app()

    def _initialize_app(self) -> None:
        """Initialize the appropriate MSAL application."""
        authority = f"https://login.microsoftonline.com/{self.settings.azure_tenant_id}"

        if self.settings.is_app_only_auth:
            # Confidential client for service/daemon scenarios
            client_secret = self.settings.azure_client_secret
            if client_secret is None:
                msg = "Client secret required for app-only auth"
                raise ValueError(msg)

            self._app = msal.ConfidentialClientApplication(
                client_id=self.settings.azure_client_id,
                client_credential=client_secret.get_secret_value(),
                authority=authority,
                token_cache=self._token_cache.cache,
            )
            logger.info("Initialized confidential client auth")
        else:
            # Public client for interactive/device code flow
            self._app = msal.PublicClientApplication(
                client_id=self.settings.azure_client_id,
                authority=authority,
                token_cache=self._token_cache.cache,
            )
            logger.info("Initialized public client auth")

    @property
    def scopes(self) -> list[str]:
        """Get the configured API scopes.

        Returns:
            List of Microsoft Graph API scopes.
        """
        return self.settings.graph_scope_list

    def is_authenticated(self) -> bool:
        """Check if there's a valid cached token.

        Returns:
            True if a valid token exists in cache.
        """
        if self._app is None:
            return False

        accounts = self._app.get_accounts()
        if not accounts:
            return False

        # Try to get token silently
        result = self._app.acquire_token_silent(
            scopes=self.scopes,
            account=accounts[0],
        )
        return result is not None and "access_token" in result

    def get_accounts(self) -> list[dict[str, Any]]:
        """Get cached accounts.

        Returns:
            List of account dictionaries from cache.
        """
        if self._app is None:
            return []
        return self._app.get_accounts()

    async def get_access_token(self) -> str:
        """Get a valid access token.

        Attempts to get a token silently from cache first.
        If no valid token exists, initiates device code flow.

        Returns:
            Valid access token string.

        Raises:
            AuthenticationError: If authentication fails.
        """
        if self._app is None:
            msg = "Authentication not initialized"
            raise AuthenticationError(msg)

        # Try silent acquisition first
        accounts = self._app.get_accounts()
        if accounts:
            result = self._app.acquire_token_silent(
                scopes=self.scopes,
                account=accounts[0],
            )
            if result and "access_token" in result:
                logger.debug("Got token from cache")
                return str(result["access_token"])

        # Need interactive auth for public client
        if isinstance(self._app, msal.PublicClientApplication):
            result = await self._device_code_flow()
        else:
            # Confidential client - use client credentials
            result = self._app.acquire_token_for_client(scopes=self.scopes)

        if result is None:
            msg = "Failed to acquire token: no result"
            raise AuthenticationError(msg)

        if "error" in result:
            error_desc = result.get("error_description", result.get("error", "Unknown error"))
            raise AuthenticationError(str(error_desc))

        if "access_token" not in result:
            msg = "No access token in result"
            raise AuthenticationError(msg)

        # Save cache after successful auth
        self._token_cache.save()
        logger.info("Authentication successful")

        return str(result["access_token"])

    async def _device_code_flow(self) -> dict[str, Any] | None:
        """Perform device code flow authentication.

        Displays a code for user to enter at microsoft.com/devicelogin.

        Returns:
            Token result dictionary.
        """
        if not isinstance(self._app, msal.PublicClientApplication):
            return None

        flow = self._app.initiate_device_flow(scopes=self.scopes)

        if "error" in flow:
            logger.error("Device code flow failed", error=flow.get("error"))
            return None
        # Display instructions to user
        import os
        import sys
        import tempfile

        msg = f"""
============================================================
🔐 Microsoft Authentication Required
============================================================

{flow['message']}

============================================================
"""
        # Write to stderr for immediate display
        sys.stderr.write(msg)
        sys.stderr.flush()

        # Write to secure temp file for reliable capture
        # Using mkstemp with restrictive permissions to prevent TOCTOU attacks
        fd, tmp_path = tempfile.mkstemp(
            prefix=".device_code_", suffix=".txt", dir=tempfile.gettempdir()
        )
        try:
            os.fchmod(fd, 0o600)  # Owner read/write only
            os.write(fd, msg.encode("utf-8"))
        finally:
            os.close(fd)
        logger.debug("Device code written securely", path=tmp_path)

        # Wait for user to complete authentication
        # Note: This is blocking, but MSAL doesn't have native async support
        result = self._app.acquire_token_by_device_flow(flow)
        return result  # type: ignore[return-value]

    def logout(self) -> None:
        """Clear all cached tokens and accounts."""
        self._token_cache.clear()
        self._initialize_app()  # Reinitialize with clean cache
        logger.info("Logged out successfully")

    def get_current_user(self) -> dict[str, Any] | None:
        """Get information about the current authenticated user.

        Returns:
            Account info dictionary or None if not authenticated.
        """
        accounts = self.get_accounts()
        if not accounts:
            return None
        return accounts[0]


class AuthenticationError(Exception):
    """Raised when authentication fails."""

    pass


@lru_cache
def get_auth_service() -> AuthService:
    """Get cached authentication service instance.

    Returns:
        Singleton AuthService instance.
    """
    return AuthService()
