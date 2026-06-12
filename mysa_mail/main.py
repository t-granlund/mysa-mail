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

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from mysa_mail.api.routes import (
    accounts,
    ai,
    brief,
    briefing,
    calendar,
    drafts,
    engine,
    groups,
    messages,
    rules,
    search,
    subscriptions,
    triage,
    websocket,
)
from mysa_mail.config import get_settings
from mysa_mail.security.headers import SecurityHeadersMiddleware
from mysa_mail.storage.database import init_db
from mysa_mail.utils.logging import configure_logging, get_logger

# The honker engine imports its own scheduled tasks at init time.
# No side-effect import of workflows/scheduled.py is needed anymore.

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

logger = get_logger(__name__)

# Application metadata
APP_NAME = "Mysa Mail"
APP_VERSION = "0.1.0"
APP_DESCRIPTION = (
    "Microsoft 365 Email Operations Agent - Intelligent email triage and classification"
)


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

    # ── Honker Engine ──────────────────────────────────────────────────
    # The engine opens the same .db file as SQLAlchemy and registers
    # typed queues (graph-ops, gmail-ops, apple-ops, unsubscribes).
    # Migrations create the change_log table (transactional outbox).
    # Scheduled jobs are registered via honker's periodic_task.
    # Task handlers are registered for the graph-ops queue.
    # Workers are started as a background asyncio task.
    app.state.engine_launched = False
    try:
        from mysa_mail.engine.core import Engine
        from mysa_mail.engine.migrations import run_migrations
        from mysa_mail.engine.scheduled import register_schedules
        from mysa_mail.engine.jobs.graph_ops import register_graph_tasks

        engine = Engine(settings.database_url)
        app.state.engine = engine
        run_migrations(engine)
        register_schedules(engine)
        register_graph_tasks(engine)
        engine.start_workers(concurrency=4)
        app.state.engine_launched = True
        logger.info("Honker engine initialized + workers started")
    except Exception:
        logger.exception("Honker engine initialization failed")
        # If the engine fails, scheduled jobs won't fire and queued
        # operations won't execute. Log loudly but don't crash —
        # the lazy expiry sweep in approval.py is the safety net.

    yield

    # Shutdown honker engine if it was initialized.
    if getattr(app.state, "engine_launched", False):
        try:
            app.state.engine.stop_workers()
            logger.info("Honker workers stopped")
        except Exception:
            logger.exception("Honker workers stop failed")
        try:
            app.state.engine.close()
            logger.info("Honker engine closed")
        except Exception:
            logger.exception("Honker engine close failed")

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

    # Configure rate limiting
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # Configure CORS - MUST be added first to ensure all responses get CORS headers
    # Restricted to specific methods and headers for security
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],  # Explicit methods only
        allow_headers=[
            "Authorization",
            "Content-Type",
            "Accept",
            "X-Request-ID",
        ],  # Explicit headers
        expose_headers=["X-Request-ID", "X-RateLimit-Remaining"],  # Expose rate limit info
    )

    # Add security headers middleware
    # Adds CSP, HSTS, X-Frame-Options, etc.
    is_production = settings.api_host != "127.0.0.1"
    app.add_middleware(
        SecurityHeadersMiddleware,
        enable_hsts=is_production,  # Only enable HSTS in production
        csp_report_only=not is_production,  # Report-only in dev
        allowed_hosts=settings.cors_origin_list if is_production else None,
    )

    # Include API routers
    api_prefix = "/api/v1"
    app.include_router(brief.router, prefix=api_prefix, tags=["Brief"])
    app.include_router(briefing.router, prefix=api_prefix, tags=["Personal Briefing"])
    app.include_router(drafts.router, prefix=api_prefix, tags=["Drafts"])
    app.include_router(groups.router, prefix=api_prefix, tags=["Groups"])
    app.include_router(messages.router, prefix=api_prefix, tags=["Messages"])
    app.include_router(triage.router, prefix=api_prefix, tags=["Triage"])
    app.include_router(rules.router, prefix=api_prefix, tags=["Rules"])
    app.include_router(subscriptions.router, prefix=api_prefix, tags=["Subscriptions"])
    app.include_router(search.router, prefix=api_prefix, tags=["Search"])
    app.include_router(ai.router, prefix=api_prefix, tags=["AI"])
    app.include_router(accounts.router, prefix=api_prefix, tags=["Accounts"])
    app.include_router(websocket.router, prefix=api_prefix, tags=["WebSocket"])
    app.include_router(calendar.router, prefix=api_prefix, tags=["Calendar"])
    app.include_router(engine.router, prefix=api_prefix, tags=["Engine"])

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
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        """Global exception handler for unhandled errors.

        Note: HTTPException is NOT caught here - FastAPI handles those
        automatically with proper status codes (401, 403, 404, etc.).

        IMPORTANT: Logs full details server-side but returns sanitized
        response to client - NO exception details are exposed!

        CORS headers are added by middleware AFTER this handler.
        """
        # Let HTTPException pass through with proper status codes!
        if isinstance(exc, HTTPException):
            raise exc

        # Log full details for debugging (server-side only)
        logger.exception(
            "Unhandled exception",
            exc_info=exc,
            extra={
                "path": request.url.path,
                "method": request.method,
            },
        )

        # Return generic message to client - NO exception details!
        # This prevents information leakage that could aid attackers
        return JSONResponse(
            status_code=500,
            content={
                "detail": "An internal error occurred. Please try again later.",
                "error_code": "INTERNAL_ERROR",
            },
        )

    return app


# Create the application instance
app = create_app()
