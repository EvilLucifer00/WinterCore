import asyncio
import json
import logging

import pytest
from test_workflow import make_run

from app.backend import MockBackend, load_context
from app.errors import BackendUnavailable, ModelUnavailable
from app.planners import MockPlanner
from app.response import build_response
from app.schemas import CandidatePlan, CandidateProposal, ChangeVenue, PlanRequest
from app.workflow import Operations, run_recovery


def proposal(resource_id="indoor_backup_b"):
    return CandidateProposal(
        status="proposed",
        candidate=CandidatePlan(
            title="Backup venue",
            summary="Switch the concert to the backup venue.",
            actions=[
                ChangeVenue(
                    type="CHANGE_VENUE",
                    target="outdoor_venue",
                    resource_id=resource_id,
                    allocated_attendees=5000,
                )
            ],
        ),
    )


class CountBackend(MockBackend):
    def __init__(self):
        super().__init__()
        self.validation_calls = 0
        self.replay_calls = 0

    async def validate_plan(self, simulation_id, plan):
        self.validation_calls += 1
        return await super().validate_plan(simulation_id, plan)

    async def replay(self, simulation_id, plan):
        self.replay_calls += 1
        return await super().replay(simulation_id, plan)


@pytest.mark.asyncio
async def test_exact_validation_binding():
    backend = CountBackend()
    run = make_run()
    snapshot = await load_context(backend, run.request)
    operations = Operations(run, snapshot, backend)
    actions = proposal().candidate.actions
    assert await operations.validate(actions)
    changed = (actions[0].model_copy(update={"allocated_attendees": 4999}),)
    assert await operations.replay(changed) is None
    assert backend.replay_calls == 0
    assert await operations.replay(actions)
    assert await operations.replay(actions)
    assert backend.replay_calls == 1


@pytest.mark.asyncio
async def test_unknown_resource_and_duplicate_do_not_trigger_backend():
    backend = CountBackend()
    result = await run_recovery(
        make_run(),
        backend,
        MockPlanner([proposal("invented"), proposal(), proposal()]),
    )
    assert [attempt.status for attempt in result.attempts] == ["rejected", "replayed", "duplicate"]
    assert result.attempts[0].violations[0].type == "UNKNOWN_RESOURCE"
    assert backend.validation_calls == 2  # Controller check and replay's independent check.
    assert backend.replay_calls == 1


@pytest.mark.asyncio
async def test_unsupported_snapshot_skips_planning():
    backend = CountBackend()
    backend._snapshot = backend._snapshot.model_copy(
        update={"supported_actions": ("SWITCH_VENDOR",)}
    )
    run = await run_recovery(make_run(), backend, MockPlanner([proposal()]))
    assert run.reason == "unsupported_actions"
    assert run.model_calls == backend.replay_calls == backend.validation_calls == 0


@pytest.mark.asyncio
async def test_budget_deadline_and_duplicate_allocation():
    backend = MockBackend()
    event = backend._snapshot.event.model_copy(
        update={
            "emergency_budget_inr": 10,
            "time_until_event_minutes": 1,
        }
    )
    backend._snapshot = backend._snapshot.model_copy(update={"event": event})
    plan = PlanRequest(snapshot_id="snap_001", actions=proposal().candidate.actions * 2)
    validation = await backend.validate_plan("sim_001", plan)
    assert not validation.is_feasible
    assert {violation.type for violation in validation.violations} == {
        "DUPLICATE_ALLOCATION",
        "BUDGET_EXCEEDED",
        "DEADLINE_EXCEEDED",
    }


@pytest.mark.asyncio
async def test_no_improvement_and_no_candidate():
    backend = MockBackend()
    backend._replay = backend._replay.model_copy(update={"impact_after": 89})
    run = await run_recovery(make_run(), backend, MockPlanner([proposal()]))
    response = build_response(run)
    assert response.status == "no_feasible_plan"
    assert response.termination_reason == "search_exhausted"
    assert response.candidate_results[0].status == "non_improving"
    assert response.impact_after is response.recommended_plan is None


@pytest.mark.asyncio
@pytest.mark.parametrize("first_improves", [False, True])
async def test_timeout_preserves_only_completed_evidence(first_improves):
    class SlowPlanner(MockPlanner):
        async def propose(self, operations):
            if not first_improves or operations.run.attempt > 1:
                await asyncio.sleep(5)
            return await super().propose(operations)

    backend = CountBackend()
    run = await run_recovery(
        make_run(agent_timeout_seconds=0.1), backend, SlowPlanner([proposal()])
    )
    assert run.reason == "timeout"
    assert backend.replay_calls == int(first_improves)
    assert build_response(run).status == ("partially_recovered" if first_improves else "timeout")
    assert run.steps[-1].status == "cancelled"


@pytest.mark.asyncio
async def test_concurrent_runs_isolation_and_log_fields(caplog):
    backend = CountBackend()
    planner = MockPlanner()
    with caplog.at_level(logging.INFO, logger="seasonforge.agent"):
        first, second = await asyncio.gather(
            *(run_recovery(make_run(), backend, planner) for _ in range(2))
        )
    assert first.execution_id != second.execution_id
    assert first.snapshot is not second.snapshot
    assert first.best.replay.replay_id != second.best.replay.replay_id
    assert first.steps[0].sequence == second.steps[0].sequence == 1
    records = [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.name == "seasonforge.agent"
    ]
    assert records
    assert {record["request_id"] for record in records} == {first.request_id, second.request_id}
    assert all("prompt" not in record and "authorization" not in record for record in records)


@pytest.mark.asyncio
async def test_upstream_failure_preserves_an_improvement():
    run = await run_recovery(
        make_run(),
        MockBackend(),
        MockPlanner([proposal(), ModelUnavailable()]),
    )
    assert build_response(run).status == "partially_recovered"
    assert run.reason == "model_unavailable"


def test_real_backend_never_falls_back():
    from fastapi.testclient import TestClient

    from app.config import Settings
    from app.main import create_app

    class UnavailableBackend:
        async def get_snapshot(self, simulation_id):
            raise BackendUnavailable

    app = create_app(
        Settings(use_mock_backend=False), backend_factory=lambda run: UnavailableBackend()
    )
    with TestClient(app) as client:
        response = client.post("/api/v1/recovery", json=make_run().request.model_dump())
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "backend_unavailable"
