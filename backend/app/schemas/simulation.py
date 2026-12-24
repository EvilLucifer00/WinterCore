"""Simulation request, execution, log, batch, and history schemas."""

from typing import Any, Optional

from pydantic import Field, ValidationInfo, field_validator

from app.schemas.common import APIBaseModel, APIRequestModel
from app.schemas.impact import ResourceShortage
from app.schemas.scenario import FailureInjection


class SimulationLogEntry(APIBaseModel):
    step: int
    timestamp: str
    phase: str
    node_id: Optional[str] = None
    status: Optional[str] = None
    edge_ids: list[str] = Field(default_factory=list)
    message: str
    event_type: Optional[str] = None
    cause: Optional[str] = None
    previous_status: Optional[str] = None
    current_status: Optional[str] = None

    @field_validator("cause", mode="before")
    @classmethod
    def omit_legacy_failure_note(cls, value: Any, info: ValidationInfo) -> Any:
        # Older root entries stored the submitted note. Dependency entries use a node ID.
        if info.data.get("phase") == "root":
            return None
        return value


class SimulationRequest(APIRequestModel):
    event_id: str = Field(..., min_length=1, max_length=64)
    scenario: FailureInjection


class BatchSimulationRequest(APIRequestModel):
    event_id: str = Field(..., min_length=1, max_length=64)
    scenario_ids: Optional[list[str]] = Field(default=None, max_length=50)


class SimulationScenarioSummary(APIBaseModel):
    type: str
    label: str
    target_node: Optional[str] = None
    severity: float
    cause: str = ""


class SimulationResult(APIBaseModel):
    simulation_id: str
    event_id: str
    status: str = "completed"
    scenario: SimulationScenarioSummary
    root_cause: str
    directly_affected: list[str] = Field(default_factory=list)
    indirectly_affected: list[str] = Field(default_factory=list)
    affected_edge_ids: list[str] = Field(default_factory=list)
    node_statuses: dict[str, str] = Field(default_factory=dict)
    failure_paths: list[list[str]] = Field(default_factory=list)
    impact_score: float = 0
    severity_label: str = "Low"
    affected_attendees: int = 0
    schedule_delay_minutes: int = 0
    available_budget_inr: float = 0
    available_resources: list[str] = Field(default_factory=list)
    resource_shortages: list[ResourceShortage] = Field(default_factory=list)
    impact_breakdown: dict[str, Any] = Field(default_factory=dict)
    snapshot_id: str
    created_at: str
    logs: list[SimulationLogEntry] = Field(default_factory=list)


class BatchScenarioResultItem(APIBaseModel):
    rank: int
    simulation_id: str
    scenario_type: str
    scenario_label: str
    category: str
    target_node: str
    impact_score: float
    severity: str
    affected_nodes: int
    affected_attendees: int
    schedule_delay_minutes: int


class CriticalDependencyItem(APIBaseModel):
    node_id: str
    label: str
    dependent_count: int
    avg_impact: float


class BatchSimulationResponse(APIBaseModel):
    event_id: str
    executed_at: str
    total_scenarios: int
    critical_dependencies: list[CriticalDependencyItem] = Field(default_factory=list)
    results: list[BatchScenarioResultItem] = Field(default_factory=list)


class SimulationHistoryItem(APIBaseModel):
    simulation_id: str
    event_id: str
    event_name: str
    scenario_label: str
    severity: str
    impact_score_before: float
    impact_score_after: Optional[float] = None
    recovery_status: str = "Pending"
    recommended_strategy: str = "Not generated"
    executed_at: str
