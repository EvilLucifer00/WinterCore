from app.engine.graph.graph_builder import build_graph
from app.engine.simulation.failure_injector import inject_failure
from app.engine.simulation.state import SimulationState


def test_inject_venue_failure(sample_event):
    graph = build_graph(sample_event)
    state = SimulationState.from_event_and_graph(sample_event, graph)
    target, sev = inject_failure(
        state,
        {"type": "venue_unavailable", "target_node": "outdoor_venue", "severity": 1.0},
    )
    assert target == "outdoor_venue"
    assert sev == 100.0
    assert state.nodes["outdoor_venue"].status == "failed"
    assert state.nodes["outdoor_venue"].available is False
