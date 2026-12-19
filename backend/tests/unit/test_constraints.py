from app.engine.constraints.validator import validate_constraints_raw, validate_recovery_plan
from app.engine.graph.graph_builder import build_graph
from app.engine.simulation.state import SimulationState


def test_budget_and_capacity_rejected_raw():
    res = validate_constraints_raw(
        available_budget=100000,
        recovery_cost=120000,
        required_capacity=5000,
        available_capacity=3000,
    )
    assert res["is_feasible"] is False
    types = {v["type"] for v in res["violations"]}
    assert "BUDGET_EXCEEDED" in types
    assert "INSUFFICIENT_CAPACITY" in types


def test_time_exceeded_rejected(sample_event):
    graph = build_graph(sample_event)
    state = SimulationState.from_event_and_graph(sample_event, graph)
    res = validate_recovery_plan(
        state,
        [{"type": "CHANGE_VENUE", "target": "outdoor_venue", "resource_id": "aux_dome", "allocated_attendees": 5000}],
        graph=graph,
    )
    assert res["is_feasible"] is False
    types = {v["type"] for v in res["violations"]}
    assert "BUDGET_EXCEEDED" in types
    assert "TIME_EXCEEDED" in types


def test_double_allocation_rejected(sample_event):
    graph = build_graph(sample_event)
    state = SimulationState.from_event_and_graph(sample_event, graph)
    res = validate_recovery_plan(
        state,
        [
            {"type": "CHANGE_VENUE", "target": "outdoor_venue", "resource_id": "indoor_backup", "allocated_attendees": 2000},
            {"type": "REALLOCATE_RESOURCE", "target": "stage_setup", "resource_id": "indoor_backup", "allocated_attendees": 2000},
        ],
        graph=graph,
    )
    assert res["is_feasible"] is False
    assert any(v["type"] == "DOUBLE_ALLOCATION" for v in res["violations"])


def test_no_feasible_recovery_returns_violations(sample_event):
    graph = build_graph(sample_event)
    state = SimulationState.from_event_and_graph(sample_event, graph)
    state.resources.clear()
    res = validate_recovery_plan(
        state,
        [{"type": "CHANGE_VENUE", "target": "outdoor_venue", "resource_id": "missing_hall", "allocated_attendees": 5000}],
        graph=graph,
    )
    assert res["is_feasible"] is False
    assert any(v["type"] == "RESOURCE_UNAVAILABLE" for v in res["violations"])
