from fastapi.testclient import TestClient

from app.main import app


def test_simulation_and_batch_flow():
    client = TestClient(app)
    sim_res = client.post(
        "/api/v1/simulations",
        json={
            "event_id": "evt_001",
            "scenario": {"type": "power_failure", "target_node": "power_supply", "severity": 95},
        },
    )
    assert sim_res.status_code == 200
    sim = sim_res.json()
    assert sim["root_cause"] == "power_supply"
    assert len(sim["logs"]) > 0

    batch_res = client.post("/api/v1/simulations/batch", json={"event_id": "evt_001"})
    assert batch_res.status_code == 200
    assert batch_res.json()["total_scenarios"] >= 5
