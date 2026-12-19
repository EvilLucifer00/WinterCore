from app.engine.graph.graph_builder import add_arrangement, add_dependency, build_graph, remove_dependency
from app.engine.graph.graph_serializer import graph_to_json, json_to_graph


def test_build_graph_and_serialize(sample_event):
    graph = build_graph(sample_event)
    assert graph.number_of_nodes() == 6
    assert graph.number_of_edges() == 3

    payload = graph_to_json(graph)
    assert payload["event_id"] == sample_event["id"]
    assert len(payload["nodes"]) == 6
    assert len(payload["edges"]) == 3

    rebuilt = json_to_graph(payload)
    assert rebuilt.number_of_nodes() == 6
    assert rebuilt.number_of_edges() == 3


def test_add_and_remove_dependency(sample_event):
    graph = build_graph(sample_event)
    add_arrangement(graph, {"id": "vip_cabin", "name": "VIP Cabin", "type": "vip_cabin"})
    edge_id = add_dependency(graph, {"source": "outdoor_venue", "target": "vip_cabin", "type": "all_required"})
    assert graph.number_of_nodes() == 7
    assert graph.number_of_edges() == 4
    assert remove_dependency(graph, edge_id) is True
    assert graph.number_of_edges() == 3
