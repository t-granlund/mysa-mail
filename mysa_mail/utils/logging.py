"""Structured logging setup with optional structlog support.

This module provides logging with optional structlog for enhanced
structured logging. Falls back to standard library logging if
structlog is not installed.

Example:
    >>> from mysa_mail.utils.logging import get_logger
    >>> logger = get_logger(__name__)
    >>> logger.info("Processing email", extra={"message_id": "abc123"})

"""

import logging
import sys
from typing import Any, Protocol, runtime_checkable

_configured = False
_use_structlog = False

# Try to import structlog, fallback to standard logging
try:
    import structlog
    from structlog.typing import Processor

    _use_structlog = True
except ImportError:
    structlog = None  # type: ignore[assignment]
    Processor = Any  # type: ignore[assignment,misc]


@runtime_checkable
class Logger(Protocol):
    """Protocol for logger interface."""

    def debug(self, msg: str, *args: Any, **kwargs: Any) -> None: ...
    def info(self, msg: str, *args: Any, **kwargs: Any) -> None: ...
    def warning(self, msg: str, *args: Any, **kwargs: Any) -> None: ...
    def error(self, msg: str, *args: Any, **kwargs: Any) -> None: ...
    def exception(self, msg: str, *args: Any, **kwargs: Any) -> None: ...


class StandardLoggerAdapter:
    """Adapter to make standard logging work like structlog.

    Accepts keyword arguments and includes them in the log message.
    """

    def __init__(self, logger: logging.Logger) -> None:
        self._logger = logger

    def _format_message(self, msg: str, **kwargs: Any) -> str:
        """Format message with keyword arguments."""
        if kwargs:
            extra_str = " ".join(f"{k}={v!r}" for k, v in kwargs.items())
            return f"{msg} [{extra_str}]"
        return msg

    def debug(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._logger.debug(self._format_message(msg, **kwargs), *args)

    def info(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._logger.info(self._format_message(msg, **kwargs), *args)

    def warning(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._logger.warning(self._format_message(msg, **kwargs), *args)

    def error(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._logger.error(self._format_message(msg, **kwargs), *args)

    def exception(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._logger.exception(self._format_message(msg, **kwargs), *args)


def configure_logging(
    level: str = "INFO",
    json_output: bool = False,
) -> None:
    """Configure structured logging.

    Sets up structlog with appropriate processors for either
    development (pretty console) or production (JSON) output.
    Falls back to standard logging if structlog is not available.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        json_output: If True, output JSON instead of pretty console.
    """
    global _configured

    if _configured:
        return

    log_level = getattr(logging, level.upper(), logging.INFO)

    if _use_structlog and structlog is not None:
        # Use structlog for enhanced logging
        shared_processors: list[Any] = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.stdlib.ExtraAdder(),
        ]

        if json_output:
            processors: list[Any] = [
                *shared_processors,
                structlog.processors.format_exc_info,
                structlog.processors.JSONRenderer(),
            ]
        else:
            processors = [
                *shared_processors,
                structlog.dev.ConsoleRenderer(
                    colors=True,
                    exception_formatter=structlog.dev.plain_traceback,
                ),
            ]

        structlog.configure(
            processors=processors,
            wrapper_class=structlog.make_filtering_bound_logger(log_level),
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )

    # Always configure standard library logging
    logging.basicConfig(
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stderr,
        level=log_level,
    )

    _configured = True


def get_logger(name: str | None = None) -> Any:
    """Get a configured logger instance.

    Args:
        name: Logger name, typically __name__.

    Returns:
        Configured logger (structlog BoundLogger or StandardLoggerAdapter).
    """
    # Ensure logging is configured
    if not _configured:
        configure_logging()

    if _use_structlog and structlog is not None:
        return structlog.get_logger(name)
    else:
        return StandardLoggerAdapter(logging.getLogger(name))


def log_context(**kwargs: Any) -> Any:
    """Add context variables to all subsequent log calls.

    Context is automatically included in all log messages within
    the current context (async task, thread, etc.).

    Args:
        **kwargs: Key-value pairs to add to log context.

    Returns:
        Context manager for temporary context.
    """
    if _use_structlog and structlog is not None:
        return structlog.contextvars.bind_contextvars(**kwargs)
    else:
        # No-op context manager for standard logging
        from contextlib import nullcontext

        return nullcontext()


def clear_context() -> None:
    """Clear all context variables."""
    if _use_structlog and structlog is not None:
        structlog.contextvars.clear_contextvars()
