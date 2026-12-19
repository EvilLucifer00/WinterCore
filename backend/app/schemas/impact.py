"""Impact calculation and scoring schemas."""

from pydantic import Field

from app.schemas.common import APIBaseModel


class ImpactMetrics(APIBaseModel):
    critical_disruption: float = Field(default=0.0, ge=0.0, le=100.0)
    affected_attendees: float = Field(default=0.0, ge=0.0, le=100.0)
    schedule_delay: float = Field(default=0.0, ge=0.0, le=100.0)
    resource_shortage: float = Field(default=0.0, ge=0.0, le=100.0)
    budget_overrun: float = Field(default=0.0, ge=0.0, le=100.0)


class ImpactScore(APIBaseModel):
    score: float = Field(default=0.0, ge=0.0, le=100.0)
    severity_label: str = "Low"
    metrics: ImpactMetrics = Field(default_factory=ImpactMetrics)
    affected_attendees_count: int = 0
    schedule_delay_minutes: int = 0
    weights: dict[str, float] = Field(default_factory=dict)


class ResourceShortage(APIBaseModel):
    resource: str
    required: float
    available: float
    unit: str = "units"
