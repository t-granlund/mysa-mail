"""Audit logging service for Mysa Mail.

Provides immutable audit logging for security-sensitive operations:
- Email send/delete operations
- Authentication events
- Rule changes
- Configuration changes
- Access violations

Audit logs are stored in a separate SQLite database for security isolation.
"""

import asyncio
import json
import sqlite3
import uuid
from datetime import datetime, UTC
from enum import StrEnum
from functools import lru_cache, partial
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


class AuditEventType(StrEnum):
    """Types of auditable events."""
    
    # Authentication
    AUTH_LOGIN = "auth.login"
    AUTH_LOGOUT = "auth.logout"
    AUTH_FAILED = "auth.failed"
    AUTH_TOKEN_REFRESH = "auth.token_refresh"
    
    # Email operations
    EMAIL_READ = "email.read"
    EMAIL_SEND = "email.send"
    EMAIL_DRAFT_CREATE = "email.draft.create"
    EMAIL_DRAFT_UPDATE = "email.draft.update"
    EMAIL_DRAFT_DELETE = "email.draft.delete"
    EMAIL_DELETE = "email.delete"
    EMAIL_MOVE = "email.move"
    EMAIL_CATEGORIZE = "email.categorize"
    EMAIL_FLAG = "email.flag"
    
    # Rule operations
    RULE_CREATE = "rule.create"
    RULE_UPDATE = "rule.update"
    RULE_DELETE = "rule.delete"
    RULE_ENABLE = "rule.enable"
    RULE_DISABLE = "rule.disable"
    
    # Subscription operations
    SUBSCRIPTION_UNSUBSCRIBE = "subscription.unsubscribe"
    SUBSCRIPTION_KEEP = "subscription.keep"
    
    # Configuration
    CONFIG_CHANGE = "config.change"
    
    # Security events
    SECURITY_RATE_LIMIT = "security.rate_limit"
    SECURITY_INVALID_INPUT = "security.invalid_input"
    SECURITY_ACCESS_DENIED = "security.access_denied"
    SECURITY_SUSPICIOUS = "security.suspicious"
    # Emitted by SecretBox.decrypt() in permissive mode whenever a stored
    # secret is read back without the 'enc::v1::' sentinel. The migration
    # observability signal — once this stops firing, flip Settings.secrets_strict
    # to True. Schema (pinned by Personal-Assistant-gct AC, do NOT add value/hash):
    #   details = {
    #       "caller": "<module>:<function>",         # call site, no args
    #       "secret_key": "<lookup-key>",            # e.g. 'oauth.access_token'
    #       "sentinel_expected": "enc::v1::",        # constant, for grep-ability
    #   }
    SECRET_LEGACY_PLAINTEXT_READ = "security.secret_legacy_plaintext_read"
    
    # API events
    API_REQUEST = "api.request"
    API_ERROR = "api.error"

    # AI events (per HONKER_ARCHITECTURE_ADR.md §7.1)
    AI_INFERENCE = "ai.inference"
    AI_INFERENCE_DENIED = "ai.inference_denied"  # cloud requested but consent off


class AuditEvent(BaseModel):
    """An auditable event."""
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    event_type: AuditEventType
    
    # Actor information
    user_id: str | None = None
    user_email: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    
    # Resource information
    resource_type: str | None = None  # e.g., "message", "rule", "draft"
    resource_id: str | None = None
    
    # Event details
    action: str | None = None  # Human-readable action description
    details: dict[str, Any] = Field(default_factory=dict)
    
    # Result
    success: bool = True
    error_message: str | None = None
    
    # Request context
    request_id: str | None = None
    endpoint: str | None = None
    method: str | None = None


class AuditLogger:
    """
    Audit logging service.
    
    Stores audit events in an isolated SQLite database.
    Events are immutable - no update or delete operations.
    """
    
    def __init__(self, db_path: Path | None = None):
        """
        Initialize audit logger.
        
        Args:
            db_path: Path to audit database. Defaults to ~/.mysa_mail/audit.db
        """
        if db_path is None:
            db_path = Path.home() / ".mysa_mail" / "audit.db"
        
        self.db_path = db_path
        self._initialized = False
        self._lock = asyncio.Lock()
    
    async def _ensure_initialized(self) -> None:
        """Ensure database is initialized."""
        if self._initialized:
            return
        
        async with self._lock:
            if self._initialized:
                return
            
            # Ensure directory exists
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Create table using sync sqlite3 in thread pool
            def init_db() -> None:
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS audit_events (
                            id TEXT PRIMARY KEY,
                            timestamp TEXT NOT NULL,
                            event_type TEXT NOT NULL,
                            user_id TEXT,
                            user_email TEXT,
                            ip_address TEXT,
                            user_agent TEXT,
                            resource_type TEXT,
                            resource_id TEXT,
                            action TEXT,
                            details TEXT,
                            success INTEGER NOT NULL DEFAULT 1,
                            error_message TEXT,
                            request_id TEXT,
                            endpoint TEXT,
                            method TEXT
                        )
                    """)
                    
                    # Create indexes for common queries
                    conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_audit_timestamp 
                        ON audit_events(timestamp DESC)
                    """)
                    conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_audit_event_type 
                        ON audit_events(event_type)
                    """)
                    conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_audit_user 
                        ON audit_events(user_id)
                    """)
                    conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_audit_resource 
                        ON audit_events(resource_type, resource_id)
                    """)
                    
                    conn.commit()
            
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, init_db)
            
            self._initialized = True
            logger.info("Audit logger initialized", db_path=str(self.db_path))
    
    async def log(self, event: AuditEvent) -> str:
        """
        Log an audit event.
        
        Args:
            event: The audit event to log
        
        Returns:
            The event ID
        """
        await self._ensure_initialized()
        
        def insert_event() -> None:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO audit_events (
                        id, timestamp, event_type, user_id, user_email,
                        ip_address, user_agent, resource_type, resource_id,
                        action, details, success, error_message,
                        request_id, endpoint, method
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        event.id,
                        event.timestamp.isoformat(),
                        event.event_type.value,
                        event.user_id,
                        event.user_email,
                        event.ip_address,
                        event.user_agent,
                        event.resource_type,
                        event.resource_id,
                        event.action,
                        json.dumps(event.details) if event.details else None,
                        1 if event.success else 0,
                        event.error_message,
                        event.request_id,
                        event.endpoint,
                        event.method,
                    ),
                )
                conn.commit()
        
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, insert_event)
        
        logger.debug(
            "Audit event logged",
            event_id=event.id,
            event_type=event.event_type,
            user_id=event.user_id,
        )
        
        return event.id
    
    async def log_event(
        self,
        event_type: AuditEventType,
        *,
        user_id: str | None = None,
        user_email: str | None = None,
        ip_address: str | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        action: str | None = None,
        details: dict[str, Any] | None = None,
        success: bool = True,
        error_message: str | None = None,
        request_id: str | None = None,
        endpoint: str | None = None,
        method: str | None = None,
    ) -> str:
        """
        Convenience method to create and log an event.
        
        Returns:
            The event ID
        """
        event = AuditEvent(
            event_type=event_type,
            user_id=user_id,
            user_email=user_email,
            ip_address=ip_address,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            details=details or {},
            success=success,
            error_message=error_message,
            request_id=request_id,
            endpoint=endpoint,
            method=method,
        )
        return await self.log(event)
    
    async def query(
        self,
        *,
        event_type: AuditEventType | None = None,
        user_id: str | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        success: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditEvent]:
        """
        Query audit events.
        
        Args:
            event_type: Filter by event type
            user_id: Filter by user ID
            resource_type: Filter by resource type
            resource_id: Filter by resource ID
            start_time: Filter events after this time
            end_time: Filter events before this time
            success: Filter by success status
            limit: Maximum results
            offset: Skip this many results
        
        Returns:
            List of matching audit events
        """
        await self._ensure_initialized()
        
        conditions = []
        params: list[Any] = []
        
        if event_type:
            conditions.append("event_type = ?")
            params.append(event_type.value)
        
        if user_id:
            conditions.append("user_id = ?")
            params.append(user_id)
        
        if resource_type:
            conditions.append("resource_type = ?")
            params.append(resource_type)
        
        if resource_id:
            conditions.append("resource_id = ?")
            params.append(resource_id)
        
        if start_time:
            conditions.append("timestamp >= ?")
            params.append(start_time.isoformat())
        
        if end_time:
            conditions.append("timestamp <= ?")
            params.append(end_time.isoformat())
        
        if success is not None:
            conditions.append("success = ?")
            params.append(1 if success else 0)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        
        query_sql = f"""
            SELECT * FROM audit_events
            WHERE {where_clause}
            ORDER BY timestamp DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        
        def run_query() -> list[dict[str, Any]]:
            results = []
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute(query_sql, params)
                for row in cursor:
                    results.append(dict(row))
            return results
        
        loop = asyncio.get_event_loop()
        rows = await loop.run_in_executor(None, run_query)
        return [self._row_to_event(row) for row in rows]
    
    def _row_to_event(self, row: dict[str, Any]) -> AuditEvent:
        """Convert a database row to an AuditEvent."""
        return AuditEvent(
            id=row["id"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
            event_type=AuditEventType(row["event_type"]),
            user_id=row["user_id"],
            user_email=row["user_email"],
            ip_address=row["ip_address"],
            user_agent=row["user_agent"],
            resource_type=row["resource_type"],
            resource_id=row["resource_id"],
            action=row["action"],
            details=json.loads(row["details"]) if row["details"] else {},
            success=bool(row["success"]),
            error_message=row["error_message"],
            request_id=row["request_id"],
            endpoint=row["endpoint"],
            method=row["method"],
        )
    
    async def count(
        self,
        *,
        event_type: AuditEventType | None = None,
        success: bool | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> int:
        """
        Count audit events matching criteria.
        """
        await self._ensure_initialized()
        
        conditions = []
        params: list[Any] = []
        
        if event_type:
            conditions.append("event_type = ?")
            params.append(event_type.value)
        
        if success is not None:
            conditions.append("success = ?")
            params.append(1 if success else 0)
        
        if start_time:
            conditions.append("timestamp >= ?")
            params.append(start_time.isoformat())
        
        if end_time:
            conditions.append("timestamp <= ?")
            params.append(end_time.isoformat())
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        query_sql = f"SELECT COUNT(*) FROM audit_events WHERE {where_clause}"
        
        def run_count() -> int:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(query_sql, params)
                row = cursor.fetchone()
                return row[0] if row else 0
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, run_count)


# Global audit logger instance
_audit_logger: AuditLogger | None = None


def get_audit_logger() -> AuditLogger:
    """Get the global audit logger instance."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger
