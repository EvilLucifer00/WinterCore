"""Event configuration schemas aligned with both frontend and AI agent contracts."""

from typing import Any, Optional

from pydantic import Field

from app.schemas.arrangement import Arrangement
from app.schemas.common import APIBaseModel, APIRequestModel
from app.schemas.resource import Resource


class DependencyInput(APIRequestModel):
    id: Optional[str] = Field(default=None, max_length=128)
    source: str = Field(..., min_length=1, max_length=128)
    target: str = Field(..., min_length=1, max_length=128)
    type: str = Field(default="all_required", max_length=64)
    required: bool = True
    condition: Optional[str] = Field(default=None, max_length=32)
    min_capacity: Optional[float] = Field(default=None, ge=0)
    deadline_minutes: Optional[float] = Field(default=None, ge=0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class EventCreate(APIRequestModel):
    id: Optional[str] = Field(default=None, max_length=64)
    name: str = Field(..., min_length=2, max_length=200)
    occasion: str = Field(..., min_length=1, max_length=64)
    location: str = Field(default="Unspecified Location", max_length=255)
    start_datetime: Optional[str] = Field(default=None, max_length=64)
    duration_minutes: float = Field(default=240, gt=0, le=10080)
    expected_attendees: int = Field(..., gt=0, le=1000000)
    venue_type: str = Field(default="outdoor", max_length=32)
    budget_inr: float = Field(default=1000000, ge=0)
    emergency_budget_inr: float = Field(default=100000, ge=0)
    available_volunteers: int = Field(default=0, ge=0, le=100000)
    time_until_event_minutes: float = Field(default=180, ge=0, le=525600)
    description: str = Field(default="", max_length=2000)
    arrangements: list[Arrangement] = Field(default_factory=list, max_length=500)
    resources: list[Resource] = Field(default_factory=list, max_length=500)
    dependencies: list[DependencyInput] = Field(default_factory=list, max_length=2000)


class EventUpdate(APIRequestModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    occasion: Optional[str] = Field(default=None, max_length=64)
    location: Optional[str] = Field(default=None, max_length=255)
    start_datetime: Optional[str] = Field(default=None, max_length=64)
    duration_minutes: Optional[float] = Field(default=None, gt=0, le=10080)
    expected_attendees: Optional[int] = Field(default=None, gt=0, le=1000000)
    venue_type: Optional[str] = Field(default=None, max_length=32)
    budget_inr: Optional[float] = Field(default=None, ge=0)
    emergency_budget_inr: Optional[float] = Field(default=None, ge=0)
    available_volunteers: Optional[int] = Field(default=None, ge=0, le=100000)
    time_until_event_minutes: Optional[float] = Field(default=None, ge=0, le=525600)
    description: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[str] = Field(default=None, max_length=32)
    arrangements: Optional[list[Arrangement]] = Field(default=None, max_length=500)
    resources: Optional[list[Resource]] = Field(default=None, max_length=500)
    dependencies: Optional[list[DependencyInput]] = Field(default=None, max_length=2000)


class EventResponse(APIBaseModel):
    id: str
    name: str
    occasion: str
    location: str = "Unspecified Location"
    start_datetime: Optional[str] = None
    duration_minutes: float = 240
    expected_attendees: int
    venue_type: str = "outdoor"
    budget_inr: float
    emergency_budget_inr: float
    available_volunteers: int = 0
    time_until_event_minutes: float = 180
    description: str = ""
    status: str = "draft"
    created_at: str
    arrangements: list[Arrangement] = Field(default_factory=list)
    resources: list[Resource] = Field(default_factory=list)
    dependencies: list[DependencyInput] = Field(default_factory=list)
