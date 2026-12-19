from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ID = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Count = Annotated[int, Field(ge=0, strict=True)]
Measurement = Count | Annotated[float, Field(ge=0, strict=True, allow_inf_nan=False)]
PositiveCount = Annotated[int, Field(gt=0, strict=True)]
Objective = Literal["minimize_disruption", "minimize_cost"]
Mode = Literal["real", "mock"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RecoveryRequest(Contract):
    event_id: ID
    simulation_id: ID
    snapshot_id: ID
    objective: Objective = "minimize_disruption"


class Event(Contract):
    name: str
    occasion: str
    expected_attendees: Count
    emergency_budget_inr: Measurement
    time_until_event_minutes: Measurement


class Failure(Contract):
    type: ID
    cause: str
    root_cause: ID
    directly_affected: tuple[ID, ...]
    indirectly_affected: tuple[ID, ...]
    failure_paths: tuple[tuple[ID, ...], ...]


class Node(Contract):
    id: ID
    label: str
    status: ID


class Edge(Contract):
    id: ID
    source: ID
    target: ID
    type: ID
    required: Annotated[bool, Field(strict=True)]


class Graph(Contract):
    nodes: tuple[Node, ...]
    edges: tuple[Edge, ...]


class Resource(Contract):
    id: ID
    type: ID
    capacity: Count
    activation_cost_inr: Measurement
    activation_time_minutes: Measurement
    available: Annotated[bool, Field(strict=True)]
    backup_for: ID
    suitable_for: tuple[ID, ...]


class Metrics(Contract):
    affected_attendees: Count
    disrupted_arrangements: Count
    schedule_delay_minutes: Count


class Baseline(Metrics):
    impact_score: Count


class FrozenSnapshot(Contract):
    event_id: ID
    simulation_id: ID
    snapshot_id: ID
    event: Event
    failure: Failure
    graph: Graph
    resources: tuple[Resource, ...]
    supported_actions: tuple[ID, ...]
    metrics_before: Baseline

    @model_validator(mode="after")
    def check_graph(self):
        nodes = {node.id for node in self.graph.nodes}
        references = {
            self.failure.root_cause,
            *self.failure.directly_affected,
            *self.failure.indirectly_affected,
        }
        references.update(node for path in self.failure.failure_paths for node in path)
        references.update(node for edge in self.graph.edges for node in (edge.source, edge.target))
        if references - nodes or len(nodes) != len(self.graph.nodes):
            raise ValueError("Invalid graph node references or duplicate node IDs")
        if len({resource.id for resource in self.resources}) != len(self.resources):
            raise ValueError("Duplicate resource IDs")
        return self


class ChangeVenue(Contract):
    type: Literal["CHANGE_VENUE"]
    target: ID
    resource_id: ID
    allocated_attendees: PositiveCount


RecoveryAction = ChangeVenue
Actions = Annotated[tuple[RecoveryAction, ...], Field(min_length=1, max_length=5)]


class CandidatePlan(Contract):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    summary: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]
    actions: Actions


class CandidateProposal(Contract):
    status: Literal["proposed", "no_candidate"]
    candidate: CandidatePlan | None = None
    unresolved_reason: Annotated[str, StringConstraints(min_length=1, max_length=600)] | None = None

    @model_validator(mode="after")
    def check_status(self):
        if self.status == "proposed" and self.candidate and self.unresolved_reason is None:
            return self
        if self.status == "no_candidate" and self.candidate is None and self.unresolved_reason:
            return self
        raise ValueError("Provide a candidate or an unresolved reason according to status")


class PlanRequest(Contract):
    snapshot_id: ID
    actions: Actions


class OptimizationRequest(Contract):
    snapshot_id: ID
    objective: Objective


class OptimizationResult(Contract):
    snapshot_id: ID
    status: Literal["suggestions", "infeasible", "unavailable"]
    candidates: tuple[CandidatePlan, ...] = Field(default=(), max_length=10)

    @model_validator(mode="after")
    def validate_candidates(self):
        if (self.status == "suggestions") != bool(self.candidates):
            raise ValueError("Only a suggestions result may contain candidates")
        return self


class Violation(Contract):
    type: ID
    target: ID | None = None
    resource_id: ID | None = None
    required: Measurement | None = None
    available: Measurement | None = None
    shortage: Measurement | None = None
    message: str | None = None


class ValidationResult(Contract):
    snapshot_id: ID
    is_feasible: Annotated[bool, Field(strict=True)]
    estimated_cost_inr: Measurement | None = None
    activation_time_minutes: Measurement | None = None
    violations: tuple[Violation, ...]

    @model_validator(mode="after")
    def check_feasibility(self):
        if self.is_feasible and (
            self.violations
            or self.estimated_cost_inr is None
            or self.activation_time_minutes is None
        ):
            raise ValueError("Feasible validation requires cost, time and zero violations")
        if not self.is_feasible and not self.violations:
            raise ValueError("Rejected validation requires violations")
        return self


class ReplayResult(Contract):
    snapshot_id: ID
    replay_id: ID
    status: Literal["completed"]
    impact_before: Count
    impact_after: Count
    cost_inr: Measurement
    activation_time_minutes: Measurement
    metrics_after: Metrics
    remaining_failures: tuple[ID, ...]
    node_statuses: dict[ID, ID]
    graph: Graph | None = None


class ExecutionStep(Contract):
    sequence: PositiveCount
    operation: str
    status: Literal["success", "rejected", "error", "cancelled"]
    duration_ms: Count
    attempt: PositiveCount | None = None
    candidate_id: ID | None = None


class AttemptRecord(Contract):
    candidate_id: ID
    status: Literal["rejected", "duplicate", "replayed", "non_improving", "interrupted"]
    candidate: CandidatePlan
    action_signature: str
    violations: tuple[Violation, ...] = ()
    validation: ValidationResult | None = None
    replay: ReplayResult | None = None
    impact_after: Count | None = None
    cost_inr: Measurement | None = None


class RecommendedPlan(CandidatePlan):
    candidate_id: ID
    is_feasible: Literal[True] = True
    estimated_cost_inr: Measurement
    activation_time_minutes: Measurement
    replay_id: ID


class Recommendation(Contract):
    priority: Literal["high", "medium"]
    arrangement_id: ID
    action: str
    reason: str
    resource_id: ID | None = None
    requires_confirmation: bool


class RecoveryResponse(Contract):
    execution_id: ID
    event_id: ID
    simulation_id: ID
    snapshot_id: ID
    data_mode: Mode
    model_mode: Mode
    status: Literal[
        "completed",
        "partially_recovered",
        "no_recovery_needed",
        "no_feasible_plan",
        "attempt_limit_reached",
        "timeout",
        "failed",
    ]
    termination_reason: str
    unresolved_reason: str | None = None
    attempts: Count
    impact_before: Count | None
    impact_after: Count | None
    recommended_plan: RecommendedPlan | None
    candidate_results: tuple[AttemptRecord, ...]
    remaining_issues: tuple[ID, ...]
    preventive_recommendations: tuple[Recommendation, ...]
    execution_history: tuple[ExecutionStep, ...]
    recommendation_explanation: str | None = None
