from app.engine.graph.graph_builder import build_graph
from app.engine.optimization.solver import optimize_resource_allocation
from app.engine.simulation.state import SimulationState


def test_optimizer_selects_feasible_resource(sample_event):
    graph = build_graph(sample_event)
    state = SimulationState.from_event_and_graph(sample_event, graph)
    state.root_cause = "outdoor_venue"
    solution = optimize_resource_allocation(
        state,
        budget_inr=100000,
        required_capacity=5000,
        max_activation_time_minutes=120,
        allow_split_sessions=True,
    )
    assert solution.selected_resources == ["indoor_backup"]
    assert solution.total_cost_inr == 60000
    assert solution.is_feasible is True
