"""Recovery action, plan, validation, optimization, and comparison schemas."""

from typing import Any, Literal, Optional

from pydantic import Field

from app.schemas.common import APIBaseModel, APIRequestModel
from app.schemas.constraint import ConstraintViolation


class RecoveryAction(APIRequestModel):
    type: str = Field(..., min_length=1, max_length=64)
    target: str = Field(..., min_length=1, max_length=128)
    resource_id: Optional[str] = Field(default=None, max_length=128)
    allocated_attendees: Optional[float] = Field(default=None, ge=0)
    allocated_quantity: Optional[float] = Field(default=None, ge=0)
    sessions: Optional[int] = Field(default=None, ge=1, le=20)
    delay_minutes: Optional[float] = Field(default=None, ge=0)
    cost_override_inr: Optional[float] = Field(default=None, ge=0)
    parameters: dict[str, Any] = Field(default_factory=dict)


class RecoveryPlan(APIRequestModel):
    plan_id: Optional[str] = Field(default=None, max_length=64)
    title: Optional[str] = Field(default=None, max_length=255)
    snapshot_id: Optional[str] = Field(default=None, max_length=64)
    actions: list[RecoveryAction] = Field(default_factory=list, max_length=100)


class RecoveryValidationRequest(APIRequestModel):
    snapshot_id: Optional[str] = Field(default=None, max_length=64)
    actions: list[RecoveryAction] = Field(default_factory=list, max_length=100)


class RecoveryReplayRequest(APIRequestModel):
    plan_id: Optional[str] = Field(default=None, max_length=64)
    snapshot_id: Optional[str] = Field(default=None, max_length=64)
    actions: Optional[list[RecoveryAction]] = Field(default=None, max_length=100)


class OptimizeRequest(APIRequestModel):
    snapshot_id: Optional[str] = Field(default=None, max_length=64)
    objective: Optional[Literal["minimize_disruption", "minimize_cost"]] = None
    budget_inr: Optional[float] = Field(default=None, ge=0)
    required_capacity: Optional[float] = Field(default=None, ge=0)
    max_activation_time_minutes: Optional[float] = Field(default=None, ge=0)
    candidate_resource_ids: Optional[list[str]] = Field(default=None, max_length=100)
    allow_split_sessions: bool = True


class OptimizeResponse(APIBaseModel):
    status: str
    is_optimal: bool
    is_feasible: bool
    solver_backend: str
    selected_resources: list[str] = Field(default_factory=list)
    allocated_capacity: float = 0
    unresolved_demand: float = 0
    total_cost_inr: float = 0
    max_activation_time_minutes: float = 0
    actions: list[RecoveryAction] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class AgentActivityStep(APIBaseModel):
    step: int
    tool: str
    label: str
    status: str
    duration_ms: int
    summary: str


class CandidateRecoveryPlan(APIBaseModel):
    plan_id: str
    title: str
    is_feasible: bool
    status: str
    estimated_cost_inr: Optional[float]
    activation_time_minutes: Optional[float]
    impact_score_after: Optional[float]
    remaining_disruption: str
    rejection_reason: Optional[str] = None
    actions: list[RecoveryAction] = Field(default_factory=list)
    required_resources: list[str] = Field(default_factory=list)
    violations: list[ConstraintViolation] = Field(default_factory=list)


class ComparisonMetrics(APIBaseModel):
    impact_score: float
    affected_attendees: int
    disrupted_arrangements: int
    schedule_delay_minutes: int
    recovery_cost_inr: float


class RecoveryComparison(APIBaseModel):
    before: ComparisonMetrics
    after: ComparisonMetrics


class RecoveryResponse(APIBaseModel):
    simulation_id: str
    event_id: str
    job_status: str = "completed"
    recovery_status: Optional[str] = None
    termination_reason: Optional[str] = None
    unresolved_reason: Optional[str] = None
    recommended_plan_id: Optional[str] = None
    agent_activity: list[AgentActivityStep] = Field(default_factory=list)
    candidates: list[CandidateRecoveryPlan] = Field(default_factory=list)
    comparison: RecoveryComparison
    recovered_graph_state: dict[str, str] = Field(default_factory=dict)
    activated_backup_nodes: list[str] = Field(default_factory=list)
