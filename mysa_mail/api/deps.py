"""FastAPI dependency injection utilities.

This module provides dependency factories for injecting services,
database sessions, and configuration into route handlers.
"""

from collections.abc import AsyncGenerator
from typing import Annotated, Any

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from mysa_mail.classifiers.orchestrator import ClassificationOrchestrator
from mysa_mail.config import Settings, get_settings
from mysa_mail.rules.engine import RuleEngine
from mysa_mail.storage.database import get_session
from mysa_mail.workflows.approval import ApprovalWorkflow
from mysa_mail.workflows.subscription_manager import SubscriptionManager


# =============================================================================
# Settings Dependency
# =============================================================================


async def get_settings_dep() -> Settings:
    """Get application settings.

    Returns:
        Settings instance.
    """
    return get_settings()


# =============================================================================
# Database Dependencies
# =============================================================================


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session dependency.

    Yields:
        AsyncSession for database operations.
    """
    async with get_session() as session:
        yield session


# =============================================================================
# Service Singletons
# =============================================================================

# Singleton instances for stateful services
_orchestrator: ClassificationOrchestrator | None = None
_rule_engine: RuleEngine | None = None
_subscription_manager: SubscriptionManager | None = None
_approval_workflow: ApprovalWorkflow | None = None


def reset_singletons() -> None:
    """Reset all singleton instances (useful for testing)."""
    global _orchestrator, _rule_engine, _subscription_manager, _approval_workflow
    _orchestrator = None
    _rule_engine = None
    _subscription_manager = None
    _approval_workflow = None


# =============================================================================
# Classification Dependencies
# =============================================================================


async def get_orchestrator_dep() -> ClassificationOrchestrator:
    """Get classification orchestrator dependency.

    Returns:
        ClassificationOrchestrator singleton instance.
    """
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = ClassificationOrchestrator()
    return _orchestrator


async def get_rule_engine_dep() -> RuleEngine:
    """Get rule engine dependency.

    Returns:
        RuleEngine singleton instance.
    """
    global _rule_engine
    if _rule_engine is None:
        _rule_engine = RuleEngine()
    return _rule_engine


# =============================================================================
# Workflow Dependencies
# =============================================================================


async def get_subscription_manager_dep() -> SubscriptionManager:
    """Get subscription manager dependency.

    Returns:
        SubscriptionManager singleton instance.
    """
    global _subscription_manager
    if _subscription_manager is None:
        _subscription_manager = SubscriptionManager()
    return _subscription_manager


async def get_approval_workflow_dep() -> ApprovalWorkflow:
    """Get approval workflow dependency.

    Returns:
        ApprovalWorkflow singleton instance.
    """
    global _approval_workflow
    if _approval_workflow is None:
        _approval_workflow = ApprovalWorkflow()
    return _approval_workflow


# =============================================================================
# Graph Client Dependencies (shim over ProviderManager)
# =============================================================================

async def get_graph_client_dep() -> AsyncGenerator[Any, None]:
    """Get Graph client shim dependency."""
    from mysa_mail.services.graph_client import GraphClient

    client = GraphClient()
    try:
        yield client
    finally:
        await client.close()


async def get_token_from_header(
    authorization: str | None = Header(None, alias="Authorization"),
) -> str:
    """Extract Bearer token from Authorization header."""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization format. Expected 'Bearer <token>'",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = authorization[7:]
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Empty token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token


async def get_graph_client_from_token(
    token: str = Depends(get_token_from_header),
) -> AsyncGenerator[Any, None]:
    """Create GraphClient shim using the frontend's Bearer token."""
    from mysa_mail.services.graph_client import GraphClient

    client = GraphClient.from_access_token(token)
    try:
        yield client
    finally:
        await client.close()


# =============================================================================
# Type Aliases for Clean Annotations
# =============================================================================

# Settings
SettingsDep = Annotated[Settings, Depends(get_settings_dep)]

# Database
SessionDep = Annotated[AsyncSession, Depends(get_db_session)]

# Graph Client (shim)
GraphDep = Annotated[Any, Depends(get_graph_client_from_token)]

# Classification
OrchestratorDep = Annotated[ClassificationOrchestrator, Depends(get_orchestrator_dep)]
RuleEngineDep = Annotated[RuleEngine, Depends(get_rule_engine_dep)]

# Workflows
SubscriptionManagerDep = Annotated[SubscriptionManager, Depends(get_subscription_manager_dep)]
ApprovalWorkflowDep = Annotated[ApprovalWorkflow, Depends(get_approval_workflow_dep)]
