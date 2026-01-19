"""FastAPI dependency injection utilities.

This module provides dependency factories for injecting services,
database sessions, and configuration into route handlers.

All service imports are done lazily to avoid import errors when
optional dependencies (msal, httpx) are not installed.

Example:
    >>> @router.get("/messages")
    >>> async def get_messages(
    ...     graph: GraphDep,
    ...     orchestrator: OrchestratorDep,
    ... ):
    ...     messages = await graph.get_inbox_messages()
    ...     return [await orchestrator.classify(m) for m in messages]

"""

from collections.abc import AsyncGenerator
from typing import Annotated, Any, TYPE_CHECKING

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from mysa_mail.classifiers.orchestrator import ClassificationOrchestrator
from mysa_mail.config import Settings, get_settings
from mysa_mail.rules.engine import RuleEngine
from mysa_mail.storage.database import get_session
from mysa_mail.workflows.approval import ApprovalWorkflow
from mysa_mail.workflows.subscription_manager import SubscriptionManager

if TYPE_CHECKING:
    from mysa_mail.services.auth import AuthService
    from mysa_mail.services.graph_client import GraphClient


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
# Authentication Dependencies
# =============================================================================


async def get_auth_service_dep() -> "AuthService":
    """Get authentication service dependency.

    Returns:
        AuthService instance.

    Raises:
        HTTPException: If not authenticated.
    """
    from mysa_mail.services.auth import get_auth_service
    
    auth = get_auth_service()
    if not auth.is_authenticated():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Please run 'mysa-mail auth login' first.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return auth


async def get_auth_service_optional() -> "AuthService | None":
    """Get authentication service without requiring auth.

    Returns:
        AuthService if authenticated, None otherwise.
    """
    from mysa_mail.services.auth import get_auth_service
    
    auth = get_auth_service()
    if auth.is_authenticated():
        return auth
    return None


# =============================================================================
# Graph Client Dependencies
# =============================================================================


async def get_graph_client_dep(
    auth: Any = Depends(get_auth_service_dep),
) -> AsyncGenerator["GraphClient", None]:
    """Get Graph client dependency (uses CLI token cache).

    Args:
        auth: Authenticated auth service.

    Yields:
        Configured GraphClient.
    """
    from mysa_mail.services.graph_client import GraphClient
    
    client = GraphClient(auth)
    try:
        yield client
    finally:
        await client.close()


async def get_token_from_header(
    authorization: str | None = Header(None, alias="Authorization"),
) -> str:
    """Extract Bearer token from Authorization header.

    This dependency extracts and validates the Bearer token sent by
    the frontend, allowing the backend to use the frontend's token
    for Microsoft Graph API calls.

    Args:
        authorization: The Authorization header value.

    Returns:
        The extracted token string.

    Raises:
        HTTPException: If header is missing, malformed, or empty.
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header. Please sign in.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization format. Expected 'Bearer <token>'",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization[7:]  # Strip "Bearer "
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Empty token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return token


async def get_graph_client_from_token(
    token: str = Depends(get_token_from_header),
) -> AsyncGenerator["GraphClient", None]:
    """Create GraphClient using the frontend's Bearer token.

    This dependency creates a GraphClient that uses the access token
    provided by the frontend in the Authorization header, instead of
    relying on the local CLI token cache.

    Args:
        token: Access token extracted from Authorization header.

    Yields:
        Configured GraphClient using the provided token.
    """
    from mysa_mail.services.graph_client import GraphClient

    client = GraphClient.from_access_token(token)
    try:
        yield client
    finally:
        await client.close()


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
# Email Service Dependencies
# =============================================================================


async def get_email_service_dep(
    auth: Any = Depends(get_auth_service_dep),
) -> AsyncGenerator[Any, None]:
    """Get email service dependency.

    Args:
        auth: Authenticated auth service.

    Yields:
        Configured EmailService.
    """
    from mysa_mail.services.email_service import EmailService

    service = EmailService(auth)
    try:
        yield service
    finally:
        await service.close()


async def get_brief_service_dep(
    graph: Any = Depends(get_graph_client_dep),
    orchestrator: ClassificationOrchestrator = Depends(get_orchestrator_dep),
) -> Any:
    """Get brief service dependency.

    Args:
        graph: Graph client for email access.
        orchestrator: Classification orchestrator.

    Returns:
        Configured BriefService.
    """
    from mysa_mail.services.brief_service import BriefService

    return BriefService(graph, orchestrator)


# =============================================================================
# Type Aliases for Clean Annotations
# =============================================================================

# Settings
SettingsDep = Annotated[Settings, Depends(get_settings_dep)]

# Database
SessionDep = Annotated[AsyncSession, Depends(get_db_session)]

# Auth (use Any to avoid import issues)
AuthDep = Annotated[Any, Depends(get_auth_service_dep)]
OptionalAuthDep = Annotated[Any, Depends(get_auth_service_optional)]

# Graph Client (uses frontend's Bearer token)
GraphDep = Annotated[Any, Depends(get_graph_client_from_token)]
# Legacy: CLI-based token (for CLI commands only)
GraphDepCli = Annotated[Any, Depends(get_graph_client_dep)]

# Classification
OrchestratorDep = Annotated[ClassificationOrchestrator, Depends(get_orchestrator_dep)]
RuleEngineDep = Annotated[RuleEngine, Depends(get_rule_engine_dep)]

# Workflows
SubscriptionManagerDep = Annotated[SubscriptionManager, Depends(get_subscription_manager_dep)]
ApprovalWorkflowDep = Annotated[ApprovalWorkflow, Depends(get_approval_workflow_dep)]

# Services
EmailServiceDep = Annotated[Any, Depends(get_email_service_dep)]
BriefServiceDep = Annotated[Any, Depends(get_brief_service_dep)]
