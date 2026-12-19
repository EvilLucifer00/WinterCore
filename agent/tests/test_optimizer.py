import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.backend import FIXTURES, HTTPBackend
from app.config import Settings
from app.main import create_app
from app.schemas import OptimizationRequest, RecoveryResponse


@pytest.mark.parametrize(
    ("objective", "resource_id", "impact", "cost"),
    [
        ("minimize_disruption", "indoor_backup_b", 30, 80000),
        ("minimize_cost", "indoor_backup_a", 45, 60000),
    ],
)
def test_wedding_optimizer_candidates_are_verified_and_ranked(objective, resource_id, impact, cost):
    request = json.loads((FIXTURES / "wedding_request.json").read_bytes())
    request["objective"] = objective
    settings = Settings(
        _env_file=None,
        enable_optimizer=True,
        use_mock_backend=True,
        use_mock_model=True,
    )
    with TestClient(create_app(settings)) as client:
        response = client.post("/api/v1/recovery", json=request)
    assert response.status_code == 200
    result = RecoveryResponse.model_validate(response.json())
    assert result.data_mode == result.model_mode == "mock"
    assert len(result.candidate_results) == 2
    for candidate in result.candidate_results:
        assert candidate.validation and candidate.validation.is_feasible
        assert candidate.replay and candidate.replay.impact_after < result.impact_before
    assert result.recommended_plan.actions[0].resource_id == resource_id
    assert result.recommended_plan.estimated_cost_inr == cost
    assert result.impact_after == impact
    assert [step.operation for step in result.execution_history].count("optimize_resources") == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [200, 404, 405, 501, 503])
async def test_http_optimizer_contract_and_unavailability(status):
    def respond(request):
        assert request.method == "POST"
        assert request.url.path == "/api/v1/simulations/sim_002/optimize"
        assert json.loads(request.content) == {
            "snapshot_id": "snap_002",
            "objective": "minimize_cost",
        }
        return httpx.Response(status, json={"snapshot_id": "snap_002", "status": "infeasible"})

    async with httpx.AsyncClient(
        base_url="http://backend/api/v1",
        transport=httpx.MockTransport(respond),
    ) as client:
        result = await HTTPBackend(client, "exec", "req", 1).optimize(
            "sim_002",
            OptimizationRequest(snapshot_id="snap_002", objective="minimize_cost"),
        )
    assert result.status == ("infeasible" if status == 200 else "unavailable")
    assert not result.candidates
