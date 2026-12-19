from fastapi.testclient import TestClient

from app.api.dependencies import get_container
from app.main import app, create_app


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


def test_frozen_agent_contract(fresh_container):
    event = fresh_container.event_repo.get_event_by_id("evt_001")
    resources = [
        *event["resources"],
        {
            "id": "test_venue",
            "type": "venue",
            "backup_for": "outdoor_venue",
            "capacity": event["expected_attendees"],
            "activation_cost_inr": 50000.25,
            "activation_time_minutes": 30,
        },
    ]
    fresh_container.event_service.update_event("evt_001", {"resources": resources})
    run = fresh_container.simulation_service.run_single_simulation(
        "evt_001",
        {"type": "venue_unavailable", "target_node": "outdoor_venue", "severity": 95},
    )
    api = create_app()
    api.dependency_overrides[get_container] = lambda: fresh_container
    client = TestClient(api, headers={"X-Recovery-Contract": "agent-v1"})
    url = f"/api/v1/simulations/{run['simulation_id']}"
    snapshot = client.get(f"{url}/snapshot").json()
    assert snapshot["snapshot_id"] == run["snapshot_id"]
    action = {
        "type": "CHANGE_VENUE",
        "target": "outdoor_venue",
        "resource_id": "test_venue",
        "allocated_attendees": event["expected_attendees"],
    }
    plan = {"snapshot_id": snapshot["snapshot_id"], "actions": [action]}
    assert (
        client.post(
            f"{url}/validate-plan", json={**plan, "snapshot_id": "snap_sim_001"}
        ).status_code
        == 409
    )
    invalid = {**plan, "actions": [{**action, "allocated_attendees": 1}]}
    assert client.post(f"{url}/replay", json=invalid).status_code == 422
    validated = client.post(f"{url}/validate-plan", json=plan).json()
    replayed = client.post(f"{url}/replay", json=plan).json()
    assert validated["is_feasible"]
    assert replayed["cost_inr"] == validated["estimated_cost_inr"] == 50000.25
    assert replayed["impact_after"] < replayed["impact_before"]
    assert client.get(f"{url}/snapshot").json() == snapshot
    optimized = client.post(
        f"{url}/optimize",
        json={"snapshot_id": snapshot["snapshot_id"], "objective": "minimize_cost"},
    ).json()
    assert optimized["candidates"][0]["actions"] == [action]


def test_agent_outcome_reaches_recovery_dashboard(fresh_container, monkeypatch):
    async def unsupported(ids):
        return {
            **ids,
            "data_mode": "real",
            "status": "no_feasible_plan",
            "termination_reason": "unsupported_actions",
            "unresolved_reason": "The snapshot offers no supported recovery action.",
            "recommended_plan": None,
            "candidate_results": [],
            "execution_history": [],
        }

    monkeypatch.setattr(fresh_container.recovery_service.agent_client, "request_recovery_plan", unsupported)
    api = create_app()
    api.dependency_overrides[get_container] = lambda: fresh_container
    client = TestClient(api)
    response = client.post("/api/v1/simulations/sim_001/recovery")
    assert response.status_code == 200
    result = response.json()
    assert result["termination_reason"] == "unsupported_actions"
    assert result["recommended_plan_id"] is None
    assert result["comparison"]["after"] == result["comparison"]["before"]
