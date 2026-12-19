"""Failure scenario and injection schemas."""

from typing import Any, Optional

from pydantic import Field

from app.schemas.common import APIBaseModel


class ScenarioDefinition(APIBaseModel):
    id: str
    category: str
    label: str
    description: str
    default_target_node: Optional[str] = None
    default_severity: float = 80


class FailureInjection(APIBaseModel):
    type: str = Field(..., min_length=1)
    label: Optional[str] = None
    target_node: Optional[str] = None
    severity: float = Field(default=90, ge=0, le=100)
    cause: Optional[str] = None
    parameters: dict[str, Any] = Field(default_factory=dict)


class FailureScenario(APIBaseModel):
    id: Optional[str] = None
    type: str
    label: str
    category: str = "General"
    description: str = ""
    target_node: Optional[str] = None
    severity: float = Field(default=90, ge=0, le=100)
    cause: Optional[str] = None
    parameters: dict[str, Any] = Field(default_factory=dict)
