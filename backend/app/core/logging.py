"""Structured logging configuration (uses structlog when available)."""

import logging
import sys


def configure_logging(log_level: str = "INFO") -> None:
    """Configure application logging in a CloudWatch-friendly format."""
    level = getattr(logging, log_level.upper(), logging.INFO)

    try:
        import structlog

        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.JSONRenderer(),
            ],
            wrapper_class=structlog.make_filtering_bound_logger(level),
            logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
            cache_logger_on_first_use=True,
        )
    except ImportError:
        pass

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        stream=sys.stdout,
        force=True,
    )
