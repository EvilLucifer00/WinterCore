"""Arrangement and configuration schemas."""

from typing import Any, Optional

from pydantic import Field

from app.schemas.common import APIBaseModel


class ArrangementConfig(APIBaseModel):
    """Flexible attributes attached to any arrangement (capacity, stock, cost, load, etc.)."""

    capacity: Optional[float] = Field(default=None, ge=0)
    expected_demand: Optional[float] = Field(default=None, ge=0)
    booking_cost_inr: Optional[float] = Field(default=None, ge=0)
    unit_cost_inr: Optional[float] = Field(default=None, ge=0)
    quantity: Optional[float] = Field(default=None, ge=0)
    stock: Optional[float] = Field(default=None, ge=0)
    setup_time_minutes: Optional[float] = Field(default=None, ge=0)
    duration_minutes: Optional[float] = Field(default=None, ge=0)
    power_demand_kva: Optional[float] = Field(default=None, ge=0)
    staff_required: Optional[int] = Field(default=None, ge=0)
    staff_available: Optional[int] = Field(default=None, ge=0)
    deadline_minutes: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = None
    backup: Optional[str] = None


class Arrangement(APIBaseModel):
    """An arrangement/facility node participating in an event."""

    id: str = Field(..., min_length=1)
    name: Optional[str] = None
    label: Optional[str] = None
    category: Optional[str] = None
    type: str = "arrangement"
    priority: str = "medium"
    available: bool = True
    depends_on: list[str] = Field(default_factory=list)
    attributes: dict[str, Any] = Field(default_factory=dict)

    @property
    def display_name(self) -> str:
        return self.name or self.label or self.id
