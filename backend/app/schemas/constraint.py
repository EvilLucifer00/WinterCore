"""Constraint validation schemas."""

from typing import Optional

from pydantic import Field

from app.schemas.common import APIBaseModel


class ConstraintViolation(APIBaseModel):
    type: str
    required: Optional[float] = None
    available: Optional[float] = None
    shortage: float = 0
    unit: str = ""
    message: Optional[str] = None
    resource_id: Optional[str] = None


class ValidationResult(APIBaseModel):
    is_feasible: bool
    violations: list[ConstraintViolation] = Field(default_factory=list)
    estimated_cost_inr: float = 0
    activation_time_minutes: float = 0
    warnings: list[str] = Field(default_factory=list)
