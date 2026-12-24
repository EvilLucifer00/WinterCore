"""Request correlation ID and latency logging middleware."""

import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.exception_handlers import request_route, unhandled_error_handler
from app.observability.metrics import record_request

logger = logging.getLogger("seasonforge.http")


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach X-Request-ID and record request latency metrics."""

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        request.state.request_id = request_id
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:
            # Handle before the ASGI server can log the original exception and its input.
            response = await unhandled_error_handler(request, exc)
        duration_ms = (time.perf_counter() - start) * 1000.0
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-Ms"] = f"{duration_ms:.2f}"
        route = request_route(request)
        record_request(request.method, route, response.status_code, duration_ms)
        logger.info(
            "%s %s -> %s (%.1f ms) [req=%s]",
            request.method,
            route,
            response.status_code,
            duration_ms,
            request_id,
        )
        return response
