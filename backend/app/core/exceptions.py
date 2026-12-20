"""Custom application exceptions for consistent error handling."""

from typing import Any, Optional


class SeasonForgeError(Exception):
    """Base exception for all SeasonForge domain errors."""

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

    def __init__(self, message: str, details: Optional[Any] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class EventNotFoundError(SeasonForgeError):
    status_code = 404
    error_code = "EVENT_NOT_FOUND"


class ForbiddenError(SeasonForgeError):
    status_code = 403
    error_code = "FORBIDDEN"


class TemplateNotFoundError(SeasonForgeError):
    status_code = 404
    error_code = "TEMPLATE_NOT_FOUND"


class SimulationNotFoundError(SeasonForgeError):
    status_code = 404
    error_code = "SIMULATION_NOT_FOUND"


class SnapshotNotFoundError(SeasonForgeError):
    status_code = 404
    error_code = "SNAPSHOT_NOT_FOUND"


class InvalidGraphError(SeasonForgeError):
    status_code = 400
    error_code = "INVALID_GRAPH"


class InvalidScenarioError(SeasonForgeError):
    status_code = 400
    error_code = "INVALID_SCENARIO"


class ConstraintViolationError(SeasonForgeError):
    status_code = 422
    error_code = "CONSTRAINT_VIOLATION"


class SimulationError(SeasonForgeError):
    status_code = 500
    error_code = "SIMULATION_ERROR"


class OptimizationError(SeasonForgeError):
    status_code = 422
    error_code = "OPTIMIZATION_ERROR"
