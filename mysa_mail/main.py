"""FastAPI application entry point.

This module initializes the FastAPI application with all middleware,
routes, and lifecycle handlers. It serves as the main entry point for
the Mysa Mail API server.

Example:
    Run with uvicorn:
    $ uvicorn mysa_mail.main:app --reload

    Or use the CLI:
    $ mysa-mail serve
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from mysa_mail.api.routes import brief, groups, messages, rules, search, subscriptions, triage
from mysa_mail.config import get_settings
from mysa_mail.storage.database import init_db
from mysa_mail.utils.logging import configure_logging, get_logger

logger = get_logger(__name__)

# Application metadata
APP_NAME = "Mysa Mail"
APP_VERSION = "0.1.0"
APP_DESCRIPTION = "Microsoft 365 Email Operations Agent - Intelligent email triage and classification"


class HealthResponse(BaseModel):
    """Health check response model."""

    status: str
    version: str = APP_VERSION
    timestamp: datetime


class ReadyResponse(BaseModel):
    """Readiness check response model."""

    ready: bool
    database: str
    auth: str
    version: str = APP_VERSION


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler for startup and shutdown events.

    Handles initialization of database connections, logging, and other
    resources on startup, and cleanup on shutdown.

    Args:
        app: The FastAPI application instance.

    Yields:
        None during application runtime.
    """
    # Startup
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.info(
        "Starting Mysa Mail",
        version=APP_VERSION,
        log_level=settings.log_level,
    )

    # Initialize database
    try:
        await init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error("Database initialization failed", error=str(e))
        # Continue anyway - some endpoints don't need DB

    yield

    # Shutdown
    logger.info("Shutting down Mysa Mail")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application.

    This factory function creates the FastAPI app with all middleware,
    routes, and configuration applied. Use this for testing or custom
    deployment scenarios.

    Returns:
        Configured FastAPI application instance.
    """
    settings = get_settings()

    app = FastAPI(
        title=APP_NAME,
        description=APP_DESCRIPTION,
        version=APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include API routers
    api_prefix = "/api/v1"
    app.include_router(brief.router, prefix=api_prefix, tags=["Brief"])
    app.include_router(groups.router, prefix=api_prefix, tags=["Groups"])
    app.include_router(messages.router, prefix=api_prefix, tags=["Messages"])
    app.include_router(triage.router, prefix=api_prefix, tags=["Triage"])
    app.include_router(rules.router, prefix=api_prefix, tags=["Rules"])
    app.include_router(subscriptions.router, prefix=api_prefix, tags=["Subscriptions"])
    app.include_router(search.router, prefix=api_prefix, tags=["Search"])

    # =========================================================================
    # Health & Status Endpoints
    # =========================================================================

    @app.get("/", include_in_schema=False)
    async def root() -> dict[str, str]:
        """Root endpoint returning API info."""
        return {
            "name": APP_NAME,
            "version": APP_VERSION,
            "docs": "/docs",
            "health": "/health",
            "ready": "/ready",
        }

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    async def health_check() -> HealthResponse:
        """Health check endpoint for load balancers.

        Returns basic health status. Use /ready for full readiness check.
        """
        return HealthResponse(
            status="healthy",
            timestamp=datetime.now(UTC),
        )

    @app.get("/ready", response_model=ReadyResponse, tags=["Health"])
    async def readiness_check() -> ReadyResponse:
        """Readiness check for Kubernetes/deployment systems.

        Checks all dependencies are available and the service is ready
        to handle requests.
        """
        from mysa_mail.services.auth import get_auth_service
        from mysa_mail.storage.database import _engine

        # Check database
        db_status = "connected" if _engine is not None else "not_initialized"

        # Check auth
        auth = get_auth_service()
        auth_status = "authenticated" if auth.is_authenticated() else "not_authenticated"

        # Service is ready if DB is available (auth is optional for some endpoints)
        is_ready = db_status == "connected"

        return ReadyResponse(
            ready=is_ready,
            database=db_status,
            auth=auth_status,
        )

    @app.get("/version", tags=["Health"])
    async def version() -> dict[str, str]:
        """Get application version information."""
        return {
            "name": APP_NAME,
            "version": APP_VERSION,
            "python": "3.11+",
        }

    # =========================================================================
    # Exception Handlers
    # =========================================================================

    @app.exception_handler(Exception)
    async def global_exception_handler(
        request: Any,  # noqa: ARG001
        exc: Exception,
    ) -> JSONResponse:
        """Global exception handler for unhandled errors."""
        logger.exception("Unhandled exception", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    return app


# Create the application instance
app = create_app()
