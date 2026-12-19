"""Aggregate normalized impact metrics into a 0-100 impact score."""

from __future__ import annotations

from typing import Any

from app.core.constants import severity_label_for_score
from app.engine.scoring.metrics import (
    calculate_affected_attendees,
    calculate_budget_overrun,
    calculate_critical_disruption,
    calculate_resource_shortage,
    calculate_schedule_delay,
)
from app.engine.scoring.weights import IMPACT_WEIGHTS


def calculate_impact_score(metrics: dict[str, float]) -> float:
    """Weighted sum of normalized 0-100 metrics clamped to [0, 100]."""
    score = sum(
        float(metrics.get(key, 0.0)) * weight
        for key, weight in IMPACT_WEIGHTS.items()
    )
    return round(min(100.0, max(0.0, score)), 2)


def evaluate_state_impact(state: Any, recovery_cost_inr: float = 0.0) -> dict[str, Any]:
    """Calculate full impact breakdown directly from a SimulationState."""
    critical_disruption = calculate_critical_disruption(state)
    attendees_pct, attendees_count = calculate_affected_attendees(state)
    delay_pct, delay_minutes = calculate_schedule_delay(state)
    resource_shortage = calculate_resource_shortage(state)
    budget_overrun = calculate_budget_overrun(state, recovery_cost_inr=recovery_cost_inr)

    metrics = {
        "critical_disruption": critical_disruption,
        "affected_attendees": attendees_pct,
        "schedule_delay": delay_pct,
        "resource_shortage": resource_shortage,
        "budget_overrun": budget_overrun,
    }
    score = calculate_impact_score(metrics)
    return {
        "score": int(round(score)),
        "score_exact": score,
        "severity_label": severity_label_for_score(score),
        "metrics": metrics,
        "weights": dict(IMPACT_WEIGHTS),
        "affected_attendees_count": attendees_count,
        "schedule_delay_minutes": delay_minutes,
    }
