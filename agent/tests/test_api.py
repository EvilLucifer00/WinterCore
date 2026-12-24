import json

from fastapi.testclient import TestClient

from app.backend import FIXTURES
from app.config import Settings
from app.main import create_app
from app.schemas import RecoveryResponse

REQUEST = json.loads((FIXTURES / "recovery_request.json").read_text(encoding="utf-8-sig"))


def test_concert_recovery_api():
    with TestClient(create_app(Settings(_env_file=None))) as client:
        response = client.post("/api/v1/recovery", json=REQUEST, headers={"X-Request-ID": "qa-run"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "qa-run"
    body = RecoveryResponse.model_validate(response.json())
    assert body.data_mode == body.model_mode == "mock"
    assert body.status == "partially_recovered"
    assert (body.impact_before, body.impact_after) == (89, 30)
    assert body.recommended_plan.actions[0].resource_id == "indoor_backup_b"
    assert body.candidate_results[0].validation.violations[0].shortage == 2000
    assert body.candidate_results[1].replay.impact_after == body.impact_after
    assert body.preventive_recommendations
    assert [step.sequence for step in body.execution_history] == list(
        range(1, len(body.execution_history) + 1)
    )


def test_api_domain_and_transport_errors():
    with TestClient(create_app(Settings(_env_file=None))) as client:
        for changes, status, code in [
            ({"snapshot_id": "stale"}, 409, "snapshot_mismatch"),
            ({"simulation_id": "unknown"}, 404, "simulation_not_found"),
            ({"objective": "other"}, 422, None),
        ]:
            response = client.post("/api/v1/recovery", json=REQUEST | changes)
            assert response.status_code == status
            if code:
                assert response.json()["error"]["code"] == code


def test_validation_error_omits_synthetic_credentials_and_unknown_field_names():
    email = "quillwinter-7731@example.invalid"
    credential = "BENCH-NOT-A-PASSWORD-41577"
    with TestClient(create_app(Settings(_env_file=None))) as client:
        response = client.post("/api/v1/recovery", json=REQUEST | {
            "objective": credential, email: credential,
        })
    assert response.status_code == 422
    assert email not in response.text and credential not in response.text
    assert response.json()["detail"] == [
        {"loc": ["body", "objective"], "msg": "Invalid value.", "type": "literal_error"},
        {"loc": ["body"], "msg": "Unexpected field.", "type": "extra_forbidden"},
    ]
