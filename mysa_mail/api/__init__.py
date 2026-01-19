"""API layer for Mysa Mail.

This package provides the FastAPI routes and dependency injection
for the Mysa Mail REST API.

Modules:
    deps: Dependency injection factories
    routes/: Individual route handlers

Usage:
    >>> from mysa_mail.main import app
    >>> # Run with uvicorn
    >>> uvicorn.run(app, host="0.0.0.0", port=8000)

Or use dependency injection:
    >>> from mysa_mail.api.deps import GraphDep, OrchestratorDep

"""

from mysa_mail.api.deps import (
    GraphDep,
    OrchestratorDep,
    SessionDep,
    SettingsDep,
    AuthDep,
    RuleEngineDep,
    SubscriptionManagerDep,
    EmailServiceDep,
    BriefServiceDep,
)

__all__ = [
    # Dependencies (for route handlers)
    "GraphDep",
    "OrchestratorDep",
    "SessionDep",
    "SettingsDep",
    "AuthDep",
    "RuleEngineDep",
    "SubscriptionManagerDep",
    "EmailServiceDep",
    "BriefServiceDep",
]


def get_app():
    """Get the FastAPI application instance.
    
    This is a function to avoid circular imports.
    
    Returns:
        FastAPI application instance.
    """
    from mysa_mail.main import app
    return app
