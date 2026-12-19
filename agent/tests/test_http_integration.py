import json

import httpx
import pytest
from test_workflow import make_run

from app.backend import HTTPBackend, MockBackend
from app.errors import BackendContractError, BackendUnavailable, SimulationNotFound
from app.planners import MockPlanner
from app.response import build_response
from app.schemas import PlanRequest
from app.workflow import run_recovery


@pytest.mark.asyncio
async def test_http_wire_recovery_forwards_exact_ordered_actions_and_modes():
    fixture = MockBackend()
    calls = []

    async def transport(request):
        path = request.url.path
        assert path.startswith("/api/v1/simulations/sim_001/")
        assert request.headers["X-Execution-ID"] == run.execution_id
        assert request.headers["X-Request-ID"] == run.request_id
        operation = path.rsplit("/", maxsplit=1)[-1]
        payload = json.loads(request.content) if request.content else None
        calls.append((request.method, operation, payload))
        if operation == "snapshot":
            result = await fixture.get_snapshot("sim_001")
        else:
            plan = PlanRequest.model_validate(payload)
            if operation == "validate-plan":
                result = await fixture.validate_plan("sim_001", plan)
            else:
                assert operation == "replay"
                result = await fixture.replay("sim_001", plan)
        return httpx.Response(200, json=result.model_dump(mode="json"))

    run = make_run(use_mock_backend=False)
    async with httpx.AsyncClient(
        base_url="http://backend/api/v1",
        transport=httpx.MockTransport(transport),
    ) as client:
        backend = HTTPBackend(client, run.execution_id, run.request_id, 1)
        response = build_response(await run_recovery(run, backend, MockPlanner()))

    assert [call[:2] for call in calls] == [
        ("GET", "snapshot"),
        ("POST", "validate-plan"),
        ("POST", "validate-plan"),
        ("POST", "replay"),
    ]
    assert calls[2][2] == calls[3][2]
    assert calls[1][2]["actions"][0]["resource_id"] == "indoor_backup_a"
    assert calls[3][2]["actions"][0]["resource_id"] == "indoor_backup_b"
    assert (response.data_mode, response.model_mode) == ("real", "mock")
    assert (response.impact_before, response.impact_after) == (89, 30)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "payload", "error"),
    [
        (404, {"detail": "Not Found"}, BackendUnavailable),
        (404, {"detail": {"code": "simulation_not_found"}}, SimulationNotFound),
        (422, {"detail": []}, BackendContractError),
        (503, {}, BackendUnavailable),
    ],
)
async def test_snapshot_error_classification(status, payload, error):
    async with httpx.AsyncClient(
        base_url="http://backend/api/v1",
        transport=httpx.MockTransport(lambda req: httpx.Response(status, json=payload)),
    ) as client:
        with pytest.raises(error):
            await HTTPBackend(client, "exec", "req", 1).get_snapshot("sim_001")


@pytest.mark.asyncio
async def test_replay_with_wrong_baseline_is_not_accepted():
    backend = MockBackend()
    backend._replay = backend._replay.model_copy(update={"impact_before": 88})
    run = await run_recovery(make_run(), backend, MockPlanner())
    assert run.reason == "backend_contract_error"
    assert run.best is None
    assert run.attempts[-1].validation.is_feasible
    assert run.attempts[-1].replay is None
