"""Application configuration using Pydantic Settings.

This module provides centralized configuration management with environment
variable support, type validation, and sensible defaults. All configuration
is accessed through the singleton `get_settings()` function.

Example:
    >>> from mysa_mail.config import get_settings
    >>> settings = get_settings()
    >>> print(settings.azure_client_id)
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support.

    All settings can be configured via environment variables or a .env file.
    Environment variables are case-insensitive and use underscore separation.

    Attributes:
        azure_client_id: Azure AD Application (client) ID.
        azure_tenant_id: Azure AD Directory (tenant) ID.
        azure_client_secret: Optional client secret for app-only auth.
        graph_scopes: Comma-separated list of Microsoft Graph API scopes.
        database_url: SQLAlchemy async database connection string.
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        api_host: Host address for the API server.
        api_port: Port for the API server.
        api_reload: Enable auto-reload for development.
        cors_origins: Comma-separated list of allowed CORS origins.
        require_approval: Enable approval workflow for destructive actions.
        audit_logging: Enable audit logging for all operations.
        batch_size: Maximum emails to process in a single batch.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Azure AD Configuration
    azure_client_id: str = Field(
        ...,
        description="Azure AD Application (client) ID",
        min_length=36,
        max_length=36,
    )
    azure_tenant_id: str = Field(
        ...,
        description="Azure AD Directory (tenant) ID",
        min_length=36,
        max_length=36,
    )
    azure_client_secret: SecretStr | None = Field(
        default=None,
        description="Client secret for app-only authentication (optional)",
    )

    # Microsoft Graph Configuration
    graph_scopes: str = Field(
        default="Mail.Read,Mail.ReadWrite,Mail.Send,User.Read,Group.Read.All",
        description="Comma-separated Microsoft Graph API scopes",
    )

    # Database Configuration
    database_url: str = Field(
        default="sqlite+aiosqlite:///./mysa_mail.db",
        description="SQLAlchemy async database connection string",
    )

    # Logging Configuration
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Logging level",
    )

    # API Server Configuration
    api_host: str = Field(
        default="127.0.0.1",
        description="API server host address (use 0.0.0.0 for external access)",
    )
    api_port: int = Field(
        default=8000,
        description="API server port",
        ge=1,
        le=65535,
    )
    api_reload: bool = Field(
        default=False,
        description="Enable auto-reload for development",
    )

    # CORS Configuration
    cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173,http://127.0.0.1:3000",
        description="Comma-separated list of allowed CORS origins",
    )

    # Feature Flags
    require_approval: bool = Field(
        default=True,
        description="Enable approval workflow for destructive actions",
    )
    audit_logging: bool = Field(
        default=True,
        description="Enable audit logging for all operations",
    )

    # Processing Configuration
    batch_size: int = Field(
        default=50,
        description="Maximum emails to process in a single batch",
        ge=1,
        le=500,
    )

    # DBOS (Durable Workflows) Configuration
    # Separate Postgres URL for DBOS's system database (workflow state store).
    # In production (DBOS Cloud), this is injected automatically.
    # For local dev, run `dbos postgres start` and set this in .env.
    # Stored as SecretStr so the password is never leaked via repr/model_dump/logs
    # (call .get_secret_value() at the single DBOS construction site).
    dbos_system_database_url: SecretStr | None = Field(
        default=None,
        description="Postgres URL for DBOS workflow state (separate from app DB). Required in prod.",
    )

    # When True, a failed DBOS.launch() aborts startup instead of logging and
    # continuing. Keep False in Phase 1 (no workflows yet); Phase 2's PR should
    # flip this to True in production environments so workflow durability is
    # never silently unavailable.
    dbos_required: bool = Field(
        default=False,
        description="If True, DBOS.launch() failure is fatal (use in prod from Phase 2 on)",
    )

    @field_validator("azure_client_secret", mode="before")
    @classmethod
    def empty_string_to_none(cls, v: str | None) -> str | None:
        """Convert empty strings to None for optional secret fields."""
        if v == "" or v is None:
            return None
        return v

    @model_validator(mode="after")
    def require_dbos_url_when_not_local(self) -> "Settings":
        """Fail fast if DBOS is required but no system DB URL is configured.

        In production (api_host != 127.0.0.1) with dbos_required=True, a
        missing DBOS_SYSTEM_DATABASE_URL is a configuration error, not a
        silent fallback.
        """
        if self.dbos_required and self.dbos_system_database_url is None:
            msg = (
                "dbos_required=True but DBOS_SYSTEM_DATABASE_URL is not set. "
                "Either provide a Postgres URL or set dbos_required=False."
            )
            raise ValueError(msg)
        return self

    @property
    def graph_scope_list(self) -> list[str]:
        """Get Microsoft Graph scopes as a list.

        Returns:
            List of scope strings for MSAL authentication.
        """
        return [scope.strip() for scope in self.graph_scopes.split(",") if scope.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        """Get CORS origins as a list.

        Returns:
            List of allowed origin URLs.
        """
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_app_only_auth(self) -> bool:
        """Check if app-only (confidential client) authentication is configured.

        Returns:
            True if client secret is configured, False for delegated auth.
        """
        return self.azure_client_secret is not None

    @property
    def token_cache_path(self) -> Path:
        """Get the path for MSAL token cache file.

        Returns:
            Path to the token cache file in the user's home directory.
        """
        return Path.home() / ".mysa_mail" / "token_cache.json"


@lru_cache
def get_settings() -> Settings:
    """Get cached application settings instance.

    This function uses LRU caching to ensure settings are only loaded once
    from environment variables and .env file.

    Returns:
        Singleton Settings instance.

    Raises:
        ValidationError: If required settings are missing or invalid.
    """
    return Settings()  # type: ignore[call-arg]
