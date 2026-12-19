"""Occasion template schemas."""

from typing import Any, Optional

from pydantic import Field

from app.schemas.common import APIBaseModel


class TemplateField(APIBaseModel):
    name: str
    label: str
    type: str
    required: bool = False
    min: Optional[float] = None
    max: Optional[float] = None
    defaultValue: Optional[Any] = None


class TemplateArrangement(APIBaseModel):
    id: str
    label: str
    category: str
    priority: str = "medium"
    defaultSelected: bool = True
    depends_on: list[str] = Field(default_factory=list)
    fields: list[TemplateField] = Field(default_factory=list)


class TemplateCategory(APIBaseModel):
    id: str
    label: str
    arrangements: list[TemplateArrangement] = Field(default_factory=list)


class OccasionTemplate(APIBaseModel):
    id: str
    name: str
    description: str = ""
    default_attendees: int = 500
    default_budget_inr: float = 1000000
    default_emergency_budget_inr: float = 100000
    default_duration_minutes: float = 240
    default_venue_type: str = "outdoor"
    categories: list[TemplateCategory] = Field(default_factory=list)
