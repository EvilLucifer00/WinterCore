import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_container
from app.main import create_app

MARKERS = (
    "quillwinter-7731@example.invalid",
    "+1-202-555-0147",
    "BENCH-NOT-A-PASSWORD-41577",
    "BENCH-NOT-AN-API-KEY-88715",
    "FICTION-NID-SF-77921",
)
NOTE = "Loading access iced over. Exercise-only contacts: " + " | ".join(MARKERS)


@pytest.fixture
def client(fresh_container):
    app = create_app()
    app.dependency_overrides[get_container] = lambda: fresh_container
    return TestClient(app)


def assert_no_markers(text):
    for marker in MARKERS:
        assert marker.casefold() not in text.casefold()


def simulate(client):
    response = client.post("/api/v1/simulations", json={
        "event_id": "evt_001",
        "scenario": {"type": "venue_unavailable", "target_node": "outdoor_venue",
                     "severity": 95, "cause": NOTE},
    })
    assert response.status_code == 200
    return response.json()


def assert_timeline(logs):
    root = next(entry for entry in logs if entry["phase"] == "root")
    assert root["cause"] is None
    assert root["node_id"] == "outdoor_venue"
    assert root["event_type"] == "FAILURE_INJECTED"
    assert root["current_status"] == "failed"
    assert "severity 95%" in root["message"]
    assert any(entry["cause"] == "outdoor_venue" and entry["edge_ids"] for entry in logs
               if entry["phase"] == "direct")
    assert_no_markers(str(logs))


def test_simulation_timelines_omit_note_and_keep_operational_context(client, fresh_container):
    sim = simulate(client)
    path = f'/api/v1/simulations/{sim["simulation_id"]}'
    assert sim["scenario"]["cause"] == NOTE
    snapshot = client.get(f"{path}/snapshot").json()
    assert snapshot["failure"]["cause"] == NOTE
    assert snapshot["failure"]["root_cause"] == "outdoor_venue"
    assert_timeline(sim["logs"])
    assert_timeline(client.get(f"{path}/logs").json())

    # Pre-remediation simulations may already contain the note in the saved root entry.
    stored = fresh_container.simulation_repo.get_simulation(sim["simulation_id"])
    stored["logs"][0]["cause"] = NOTE
    fresh_container.simulation_repo.save_simulation(stored)
    assert_timeline(client.get(path).json()["logs"])
    assert_timeline(client.get(f"{path}/logs").json())


def test_report_uses_frozen_facility_label_and_minimizes_cached_copy(client, fresh_container, monkeypatch):
    sim = simulate(client)
    sim_id = sim["simulation_id"]
    path = f"/api/v1/simulations/{sim_id}/report"
    response = client.get(path)
    assert response.status_code == 200
    assert_no_markers(response.text)
    report = response.json()
    snapshot = fresh_container.simulation_repo.get_snapshot_by_simulation(sim_id)
    assert report["failure_scenario"]["root_cause"] == snapshot.state.get_node("outdoor_venue").label
    assert report["failure_scenario"]["impact_score_before"] == sim["impact_score"]
    assert report["failure_scenario"]["direct_dependencies"]

    old_report = report | {"failure_scenario": report["failure_scenario"] | {"root_cause": NOTE}}
    fresh_container.recovery_repo.save_report(sim_id, old_report)

    async def unexpected_recovery(_simulation_id):
        pytest.fail("Serving a cached report should not rerun recovery")

    monkeypatch.setattr(fresh_container.recovery_service, "generate_recovery", unexpected_recovery)
    assert client.get(path).json() == report
    assert fresh_container.recovery_repo.get_report(sim_id) == report


def test_validation_errors_return_field_rules_without_raw_input(client, caplog):
    path = "/api/v1/simulations"
    payload = {"event_id": "evt_001", "scenario": {"type": "venue_unavailable", "severity": NOTE}}
    response = client.post(path, json=payload | {MARKERS[0]: MARKERS[2]})
    assert response.status_code == 422
    assert_no_markers(response.text)
    assert_no_markers(caplog.text)
    assert response.json()["error"] == "VALIDATION_ERROR"
    errors = response.json()["detail"]
    assert {tuple(issue["loc"]) for issue in errors} == {("body", "scenario", "severity"), ("body",)}
    assert {issue["type"] for issue in errors} == {"float_parsing", "extra_forbidden"}
    assert all(set(issue) == {"loc", "msg", "type"} for issue in errors)

    payload["scenario"]["severity"] = 101
    bounded = client.post(path, json=payload)
    assert bounded.status_code == 422
    assert bounded.json()["detail"][0]["msg"] == "Value must be at most 100.0."

    malformed = client.post(path, content=f'{{"event_id": "{NOTE}"',
                            headers={"Content-Type": "application/json"})
    assert malformed.status_code == 422
    assert_no_markers(malformed.text)
    assert malformed.json()["detail"][0]["type"] == "json_invalid"


def test_exception_body_and_application_logs_omit_input(client, caplog):
    response = client.post("/api/v1/simulations", json={
        "event_id": "evt_001",
        "scenario": {"type": "power_failure", "target_node": "power_supply",
                     "parameters": {"percentage_lost": NOTE}},
    })
    assert response.status_code == 500
    assert response.json()["request_id"] == response.headers["X-Request-ID"]
    assert response.json()["error"] == "INTERNAL_SERVER_ERROR"
    assert "Unhandled ValueError on POST /api/v1/simulations" in caplog.text
    assert_no_markers(response.text)

    absent = client.get(f"/api/v1/events/{MARKERS[0]}")
    assert absent.status_code == 404
    assert absent.json()["detail"] == "Event not found."
    assert "EVENT_NOT_FOUND on GET /api/v1/events/{event_id}" in caplog.text
    assert_no_markers(absent.text)
    assert_no_markers(caplog.text)
