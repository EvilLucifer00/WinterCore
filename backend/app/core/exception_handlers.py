"""Centralized FastAPI exception handlers."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import SeasonForgeError

logger = logging.getLogger(__name__)

NOT_FOUND_MESSAGES = {
    "EVENT_NOT_FOUND": "Event not found.",
    "SIMULATION_NOT_FOUND": "Simulation not found.",
    "SNAPSHOT_NOT_FOUND": "Snapshot not found.",
    "TEMPLATE_NOT_FOUND": "Event template not found.",
}

VALIDATION_MESSAGES = {
    "missing": "Field required.",
    "extra_forbidden": "Unexpected field.",
    "json_invalid": "Invalid JSON body.",
    "model_attributes_type": "Expected an object.",
    "dict_type": "Expected an object.",
    "list_type": "Expected an array.",
    "string_type": "Expected a string.",
    "float_parsing": "Expected a number.",
    "float_type": "Expected a number.",
    "int_parsing": "Expected an integer.",
    "int_type": "Expected an integer.",
    "literal_error": "Choose a supported value.",
}

VALIDATION_BOUNDS = {
    "greater_than": ("gt", "Value must be greater than {limit}."),
    "greater_than_equal": ("ge", "Value must be at least {limit}."),
    "less_than": ("lt", "Value must be less than {limit}."),
    "less_than_equal": ("le", "Value must be at most {limit}."),
    "string_too_short": ("min_length", "Enter at least {limit} characters."),
    "string_too_long": ("max_length", "Enter at most {limit} characters."),
    "too_short": ("min_length", "Provide at least {limit} items."),
    "too_long": ("max_length", "Provide at most {limit} items."),
}


def request_route(request: Request) -> str:
    return getattr(request.scope.get("route"), "path", "<unmatched>")


def validation_detail(error: dict[str, Any]) -> dict[str, Any]:
    kind = error["type"]
    location = error["loc"]
    # For an extra field, the final path segment is an arbitrary request key.
    if kind == "extra_forbidden":
        location = location[:-1]
    message = VALIDATION_MESSAGES.get(kind, "Invalid value.")
    if kind in VALIDATION_BOUNDS:
        key, template = VALIDATION_BOUNDS[kind]
        limit = (error.get("ctx") or {}).get(key)
        if type(limit) in (int, float):
            message = template.format(limit=limit)
    return {"loc": location, "msg": message, "type": kind}


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    logger.error("Unhandled %s on %s %s [req=%s]", type(exc).__name__, request.method,
                 request_route(request), request_id)
    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected internal error occurred.",
            "detail": "Internal server error",
            "request_id": request_id,
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach centralized JSON error handlers to the FastAPI app."""

    @app.exception_handler(SeasonForgeError)
    async def seasonforge_error_handler(request: Request, exc: SeasonForgeError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        message = NOT_FOUND_MESSAGES.get(exc.error_code, exc.message)
        if exc.error_code == "INVALID_GRAPH" and exc.details is not None:
            message = "Invalid dependency graph. Use graph validation to review the dependencies."
        logger.warning(
            "Domain error %s on %s %s [req=%s]",
            exc.error_code,
            request.method,
            request_route(request),
            request_id,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.error_code,
                "message": message,
                "detail": message,
                "details": None,
                "request_id": request_id,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=422,
            content={
                "error": "VALIDATION_ERROR",
                "message": "Request validation failed.",
                "detail": [validation_detail(error) for error in exc.errors()],
                "request_id": request_id,
            },
        )

    app.add_exception_handler(Exception, unhandled_error_handler)
