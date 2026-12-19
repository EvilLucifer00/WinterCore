"""Application-wide constants and default thresholds."""

API_V1_PREFIX = "/api/v1"

DEFAULT_SIMULATION_SEVERITY = 90
DEFAULT_TIME_UNTIL_EVENT_MINUTES = 180
DEFAULT_EXPECTED_ATTENDEES = 5000
DEFAULT_EMERGENCY_BUDGET_INR = 100000

PRIORITY_WEIGHTS: dict[str, float] = {
    "critical": 1.0,
    "high": 0.75,
    "medium": 0.45,
    "low": 0.2,
}

SEVERITY_THRESHOLDS = (
    (75, "Critical"),
    (50, "High"),
    (25, "Moderate"),
    (0, "Low"),
)


def severity_label_for_score(score: float) -> str:
    """Map normalized 0-100 impact score to frontend severity label."""
    for threshold, label in SEVERITY_THRESHOLDS:
        if score >= threshold:
            return label
    return "Low"


MAX_SIMULATION_LOGS = 500
SNAPSHOT_TTL_SECONDS = 3600
