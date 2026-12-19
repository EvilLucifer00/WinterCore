from fastapi.testclient import TestClient

from app.main import app


def test_event_crud_and_graph_flow(sample_event):
    client = TestClient(app)
    res = client.post("/api/v1/events", json=sample_event)
    assert res.status_code == 201
    event_id = res.json()["id"]

    graph_res = client.post(f"/api/v1/events/{event_id}/graph")
    assert graph_res.status_code == 200
    graph = graph_res.json()
    assert len(graph["nodes"]) == 6

    val_res = client.post(f"/api/v1/events/{event_id}/graph/validate", json=graph)
    assert val_res.status_code == 200
    assert val_res.json()["valid"] is True
