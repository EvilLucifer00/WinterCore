from app.schemas import Recommendation, RecommendedPlan, RecoveryResponse
from app.workflow import Run

PREPARATIONS = {
    "INSUFFICIENT_CAPACITY": "Reserve a backup venue with enough confirmed capacity.",
    "BUDGET_EXCEEDED": "Review the emergency reserve and confirm activation costs.",
    "DEADLINE_EXCEEDED": "Confirm a backup with an activation time within the event deadline.",
    "INCOMPATIBLE_RESOURCE": "Confirm that the backup supports the affected arrangements.",
}


def recommendations(run: Run) -> tuple[Recommendation, ...]:
    assert run.snapshot is not None
    items = {}
    for record in run.attempts:
        for violation in record.violations:
            if violation.type not in PREPARATIONS:
                continue
            target = violation.target or run.snapshot.failure.root_cause
            items[(target, violation.type)] = Recommendation(
                priority="high",
                arrangement_id=target,
                action=PREPARATIONS[violation.type],
                reason=violation.message or f"The simulator reported {violation.type}.",
                requires_confirmation=True,
            )
    if run.best:
        for action in run.best.candidate.actions:
            items[(action.target, action.resource_id)] = Recommendation(
                priority="high",
                arrangement_id=action.target,
                resource_id=action.resource_id,
                action="Reconfirm this backup's availability and activation lead time before the event.",
                reason="The configured backup improved the modeled disruption in replay.",
                requires_confirmation=True,
            )
        assert run.best.replay is not None
        for node in run.best.replay.remaining_failures:
            items[(node, "remaining_failure")] = Recommendation(
                priority="medium",
                arrangement_id=node,
                action="Review the affected arrangement and confirm a contingency for it.",
                reason="This arrangement remained disrupted in the verified replay.",
                requires_confirmation=True,
            )
    return tuple(items.values())


def build_response(run: Run) -> RecoveryResponse:
    baseline = run.snapshot.metrics_before.impact_score if run.snapshot else None
    recommendation = None
    impact_after = None
    issues = ()
    if run.snapshot and baseline:
        failure = run.snapshot.failure
        issues = tuple(
            dict.fromkeys(
                (failure.root_cause, *failure.directly_affected, *failure.indirectly_affected)
            )
        )

    if run.best:
        replay = run.best.replay
        assert replay is not None
        impact_after, issues = replay.impact_after, replay.remaining_failures
        status = "completed" if impact_after == 0 and not issues else "partially_recovered"
        recommendation = RecommendedPlan(
            **run.best.candidate.model_dump(),
            candidate_id=run.best.candidate_id,
            estimated_cost_inr=replay.cost_inr,
            activation_time_minutes=replay.activation_time_minutes,
            replay_id=replay.replay_id,
        )
    elif run.reason == "baseline_healthy":
        status = "no_recovery_needed"
    elif run.reason == "timeout":
        status = "timeout"
    elif run.error:
        status = "failed"
    elif run.reason in {"attempt_limit_reached", "execution_limit_exceeded"}:
        status = "attempt_limit_reached"
    else:
        status = "no_feasible_plan"

    unresolved = run.unresolved_reason
    if status == "attempt_limit_reached":
        unresolved = "The bounded search ended without a verified improvement."
    elif status == "no_feasible_plan" and run.reason == "search_exhausted":
        unresolved = (
            f"The planner ended the bounded search without a verified plan. {unresolved or ''}"
        ).strip()

    return RecoveryResponse(
        execution_id=run.execution_id,
        **run.request.model_dump(exclude={"objective"}),
        data_mode="mock" if run.settings.use_mock_backend else "real",
        model_mode="mock" if run.settings.use_mock_model else "real",
        status=status,
        termination_reason=run.reason,
        unresolved_reason=unresolved,
        attempts=run.attempt,
        impact_before=baseline,
        impact_after=impact_after,
        recommended_plan=recommendation,
        candidate_results=run.attempts,
        remaining_issues=issues,
        preventive_recommendations=recommendations(run) if run.snapshot else (),
        execution_history=run.steps,
        recommendation_explanation=run.recommendation_explanation,
    )
