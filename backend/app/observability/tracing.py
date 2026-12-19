"""Lightweight tracing span context manager (uses OpenTelemetry when configured)."""

from contextlib import contextmanager
from typing import Iterator

try:
    from opentelemetry import trace

    _tracer = trace.get_tracer("seasonforge.backend")
except ImportError:  # pragma: no cover
    _tracer = None


@contextmanager
def trace_span(name: str) -> Iterator[None]:
    """Create a tracing span around critical simulation operations."""
    if _tracer is None:
        yield
        return
    with _tracer.start_as_current_span(name):
        yield
