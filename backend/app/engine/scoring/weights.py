"""Configurable weights for normalized 0-100 impact score calculation."""

IMPACT_WEIGHTS: dict[str, float] = {
    "critical_disruption": 0.35,
    "affected_attendees": 0.25,
    "schedule_delay": 0.15,
    "resource_shortage": 0.15,
    "budget_overrun": 0.10,
}
