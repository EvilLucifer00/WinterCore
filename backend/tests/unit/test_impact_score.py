from app.engine.scoring.impact_calculator import calculate_impact_score


def test_impact_score_bounds_and_weighting():
    metrics = {
        "critical_disruption": 100,
        "affected_attendees": 100,
        "schedule_delay": 100,
        "resource_shortage": 100,
        "budget_overrun": 100,
    }
    assert calculate_impact_score(metrics) == 100.0
    zero_metrics = {k: 0 for k in metrics}
    assert calculate_impact_score(zero_metrics) == 0.0
    partial = {
        "critical_disruption": 80,
        "affected_attendees": 60,
        "schedule_delay": 40,
        "resource_shortage": 50,
        "budget_overrun": 20,
    }
    assert calculate_impact_score(partial) == 58.5
