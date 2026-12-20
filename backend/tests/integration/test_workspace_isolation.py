from fastapi.testclient import TestClient

from app.main import app


def test_workspace_isolation(sample_event):
    client = TestClient(app)
    ws_a = {"X-Workspace-ID": "workspace-alice-123"}
    ws_b = {"X-Workspace-ID": "workspace-bob-456"}

    # Alice creates an event
    create_a = client.post("/api/v1/events", json=sample_event, headers=ws_a)
    assert create_a.status_code == 201
    event_a_id = create_a.json()["id"]

    # Bob cannot see Alice's event in list or direct GET
    bob_list = client.get("/api/v1/events", headers=ws_b)
    assert bob_list.status_code == 200
    bob_ids = {e["id"] for e in bob_list.json()}
    assert event_a_id not in bob_ids

    bob_get = client.get(f"/api/v1/events/{event_a_id}", headers=ws_b)
    assert bob_get.status_code == 404

    # Bob cannot update or delete Alice's event
    bob_patch = client.patch(
        f"/api/v1/events/{event_a_id}", json={"name": "Hijacked"}, headers=ws_b
    )
    assert bob_patch.status_code == 404

    bob_del = client.delete(f"/api/v1/events/{event_a_id}", headers=ws_b)
    assert bob_del.status_code == 404

    # Alice sees her own event and can run simulations on it
    alice_list = client.get("/api/v1/events", headers=ws_a)
    assert event_a_id in {e["id"] for e in alice_list.json()}

    sim_res = client.post(
        "/api/v1/simulations",
        json={
            "event_id": event_a_id,
            "scenario": {"type": "power_failure", "severity": 80},
        },
        headers=ws_a,
    )
    assert sim_res.status_code == 200
    sim_id = sim_res.json()["simulation_id"]

    # Bob cannot inspect Alice's simulation or history entry
    assert client.get(f"/api/v1/simulations/{sim_id}", headers=ws_b).status_code == 404
    bob_hist = client.get("/api/v1/simulations", headers=ws_b)
    assert sim_id not in {h["simulation_id"] for h in bob_hist.json()}

    # Shared demo evt_001 is readable by Alice & Bob, but read-only (403 on edit/delete)
    assert client.get("/api/v1/events/evt_001", headers=ws_a).status_code == 200
    assert client.delete("/api/v1/events/evt_001", headers=ws_a).status_code == 403
    assert client.patch("/api/v1/events/evt_001", json={"name": "Nope"}, headers=ws_b).status_code == 403

    # Cleanup Alice's event
    assert client.delete(f"/api/v1/events/{event_a_id}", headers=ws_a).status_code == 204
