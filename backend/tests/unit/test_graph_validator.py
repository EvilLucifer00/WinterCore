from app.engine.graph.graph_serializer import json_to_graph
from app.engine.graph.graph_validator import validate_graph


def test_valid_graph(sample_graph):
    graph = json_to_graph(sample_graph)
    result = validate_graph(graph)
    assert result["valid"] is True
    assert result["errors"] == []
    assert result["topological_order"] == ["outdoor_venue", "stage_setup", "live_performance"]


def test_invalid_dependency_reference():
    graph = json_to_graph(
        {
            "event_id": "evt_bad",
            "nodes": [{"id": "a", "label": "A", "type": "venue"}],
            "edges": [{"id": "e1", "source": "a", "target": "missing_node", "type": "all_required"}],
        }
    )
    result = validate_graph(graph)
    assert result["valid"] is False
    assert any("unknown node" in err for err in result["errors"])


def test_unsupported_dependency_cycle():
    graph = json_to_graph(
        {
            "event_id": "evt_cycle",
            "nodes": [
                {"id": "a", "label": "A", "type": "venue"},
                {"id": "b", "label": "B", "type": "infrastructure"},
                {"id": "c", "label": "C", "type": "activity"},
            ],
            "edges": [
                {"id": "e1", "source": "a", "target": "b", "type": "all_required"},
                {"id": "e2", "source": "b", "target": "c", "type": "all_required"},
                {"id": "e3", "source": "c", "target": "a", "type": "all_required"},
            ],
        }
    )
    result = validate_graph(graph)
    assert result["valid"] is False
    assert any("Circular dependency" in err for err in result["errors"])
