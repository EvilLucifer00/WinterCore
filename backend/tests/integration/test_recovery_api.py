from fastapi.testclient import TestClient

from app.main import app


def test_recovery_validate_optimize_and_report_flow():
    client = TestClient(app)
    rec_res = client.post("/api/v1/simulations/sim_001/recovery")
    assert rec_res.status_code == 200
    rec = rec_res.json()
    assert len(rec["candidates"]) >= 2

    val_res = client.post(
        "/api/v1/simulations/sim_001/validate-plan",
        json={
            "actions": [
                {
                    "type": "CHANGE_VENUE",
                    "target": "outdoor_venue",
                    "resource_id": "res_indoor_hall",
                    "allocated_attendees": 5000,
                }
            ]
        },
    )
    assert val_res.status_code == 200
    assert val_res.json()["is_feasible"] is False

    opt_res = client.post("/api/v1/simulations/sim_001/optimize", json={})
    assert opt_res.status_code == 200
    assert opt_res.json()["is_feasible"] is True

    rep_res = client.get("/api/v1/simulations/sim_001/report")
    assert rep_res.status_code == 200
    assert rep_res.json()["simulation_id"] == "sim_001"
