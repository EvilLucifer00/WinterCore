"""Preventive resilience report schemas matching frontend report page."""

from pydantic import Field

from app.schemas.common import APIBaseModel


class ReportEventSummary(APIBaseModel):
    name: str
    occasion: str
    location: str
    expected_attendees: int
    total_budget_inr: float
    emergency_budget_inr: float
    arrangements_count: int
    backups_count: int


class ReportFailureScenario(APIBaseModel):
    title: str
    root_cause: str
    direct_dependencies: list[str] = Field(default_factory=list)
    indirect_dependencies: list[str] = Field(default_factory=list)
    impact_score_before: float
    impact_score_after: float


class ReportStrategyItem(APIBaseModel):
    title: str
    cost_inr: float
    status: str
    reason: str


class ReportRecommendedStrategy(APIBaseModel):
    title: str
    required_contingency_budget_inr: float
    activation_time_minutes: float
    residual_schedule_delay_minutes: float


class ReportChecklistItem(APIBaseModel):
    id: str
    task: str
    priority: str
    owner: str


class ResilienceReport(APIBaseModel):
    report_id: str
    simulation_id: str
    event_id: str
    generated_at: str
    event_summary: ReportEventSummary
    failure_scenario: ReportFailureScenario
    strategies_evaluated: list[ReportStrategyItem] = Field(default_factory=list)
    recommended_strategy: ReportRecommendedStrategy
    remaining_vulnerabilities: list[str] = Field(default_factory=list)
    preventive_checklist: list[ReportChecklistItem] = Field(default_factory=list)
