import json
from contextlib import asynccontextmanager

import httpx
import pytest
from openai import AsyncOpenAI

from app.backend import MockBackend
from app.config import Settings
from app.errors import InvalidModelOutput, ModelUnavailable
from app.groq_model import GroqModel
from app.planners import StrandsPlanner
from app.response import build_response, explain_replay
from app.schemas import RecoveryRequest, ValidationResult, Violation
from app.workflow import Run, run_recovery


class RecordingBackend(MockBackend):
    def __init__(self, simulation_id="sim_001"):
        super().__init__(simulation_id)
        self.validated = []
        self.replayed = []

    async def validate_plan(self, simulation_id, plan):
        self.validated.extend(action.resource_id for action in plan.actions)
        return await super().validate_plan(simulation_id, plan)

    async def replay(self, simulation_id, plan):
        self.replayed.extend(action.resource_id for action in plan.actions)
        return await super().replay(simulation_id, plan)


def run_for(backend, **kwargs):
    snapshot = backend._snapshot
    payload = {key: getattr(snapshot, key) for key in ("event_id", "simulation_id", "snapshot_id")}
    return Run(RecoveryRequest(**payload), Settings(_env_file=None, model_provider="groq", **kwargs))


@asynccontextmanager
async def provider(monkeypatch, outputs):
    observed = []
    answers = iter(outputs)

    def response(request):
        payload = json.loads(request.content)
        observed.append(payload)
        answer = next(answers)
        if isinstance(answer, int):
            return httpx.Response(answer, json={"error": {"code": "invalid_api_key", "message": "fixture"}})
        return httpx.Response(200, json={"id": "synthetic", "object": "chat.completion", "created": 0,
                                        "model": "openai/gpt-oss-20b", "choices": [{"index": 0,
                                            "message": {"role": "assistant", "content": answer},
                                            "finish_reason": "stop"}]})

    async with AsyncOpenAI(api_key="synthetic", base_url="https://provider.invalid/v1", max_retries=0,
                           http_client=httpx.AsyncClient(transport=httpx.MockTransport(response))) as client:
        monkeypatch.setattr("app.planners.create_model", lambda *args: GroqModel(
            client=client, model_id="openai/gpt-oss-20b", params={"temperature": 0.1}))
        yield observed


GOOD = '{"resource_id":"indoor_backup_b"}'


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid", [
    '{"resource_id":"outdoor_venue"}', '{"resource_id":"invented_backup"}',
    '{"resource_id":"indoor_backup_a"}', '{"resource_id":7}',
    '{"resource_id":"indoor_backup_b","extra":true}', '{"resource_id":',
])
async def test_strict_schema_and_one_correction_before_backend_calls(monkeypatch, invalid):
    backend = RecordingBackend()
    async with provider(monkeypatch, [invalid, GOOD]) as sent:
        run = await run_recovery(run_for(backend), backend, StrandsPlanner())
    assert run.error is None and run.model_calls == 2 and run.model_corrections == 1
    assert run.best.replay.impact_after == 30
    assert set(backend.validated) == {"indoor_backup_b"}
    assert backend.replayed == ["indoor_backup_b"]
    assert all(call["stream"] is False and "tools" not in call for call in sent)
    schema = sent[0]["response_format"]["json_schema"]
    assert schema["strict"] and schema["schema"]["additionalProperties"] is False
    assert schema["schema"]["required"] == ["resource_id"]
    assert schema["schema"]["properties"]["resource_id"]["enum"] == ["indoor_backup_b"]
    assert "outdoor_venue" not in sent[0]["messages"][-1]["content"][0]["text"]
    assert "correction" in json.loads(sent[1]["messages"][-1]["content"][0]["text"])


@pytest.mark.asyncio
@pytest.mark.parametrize(("max_calls", "expected_calls"), [(1, 1), (12, 2)])
async def test_invalid_output_stops_at_existing_call_and_correction_budgets(monkeypatch, max_calls,
                                                                         expected_calls):
    backend = RecordingBackend()
    async with provider(monkeypatch, ['{"resource_id":"outdoor_venue"}'] * 2) as sent:
        run = await run_recovery(run_for(backend, max_model_calls=max_calls), backend, StrandsPlanner())
    assert isinstance(run.error, InvalidModelOutput)
    assert run.model_calls == len(sent) == expected_calls
    assert run.model_corrections == expected_calls - 1
    assert not backend.validated and not backend.replayed


@pytest.mark.asyncio
async def test_later_selection_error_does_not_prevent_comparing_verified_alternatives(monkeypatch):
    backend = RecordingBackend("sim_002")
    async with provider(monkeypatch, ['{"resource_id":"indoor_backup_a"}',
                                       '{"resource_id":"indoor_backup_a"}', GOOD]) as sent:
        run = await run_recovery(run_for(backend), backend, StrandsPlanner())
    assert run.error is None and run.model_corrections == 1 and len(sent) == 3
    assert run.best.candidate.actions[0].resource_id == "indoor_backup_b"
    assert backend.replayed == ["indoor_backup_a", "indoor_backup_b"]
    for request in sent[1:]:
        assert request["response_format"]["json_schema"]["schema"]["properties"]["resource_id"]["enum"] == [
            "indoor_backup_b"
        ]


@pytest.mark.asyncio
async def test_infeasible_prerequisite_is_reported_with_validation_evidence(monkeypatch):
    class PrerequisiteBackend(RecordingBackend):
        async def validate_plan(self, sim_id, plan):
            self.validated.append(plan.actions[0].resource_id)
            return ValidationResult(snapshot_id=plan.snapshot_id, is_feasible=False,
                                    violations=(Violation(type="DEPENDENCY_UNSATISFIED"),))

    backend = PrerequisiteBackend()
    async with provider(monkeypatch, [GOOD]) as sent:
        response = build_response(await run_recovery(run_for(backend), backend, StrandsPlanner()))
    assert len(sent) == 1 and backend.validated == ["indoor_backup_b"] and not backend.replayed
    assert response.status == "no_feasible_plan" and response.termination_reason == "search_exhausted"
    assert "dependency unsatisfied" in response.unresolved_reason
    assert response.recommended_plan is response.recommendation_explanation is None


@pytest.mark.asyncio
async def test_no_eligible_venue_requires_no_provider_or_backend_validation(monkeypatch):
    backend = RecordingBackend()
    backend._snapshot = backend._snapshot.model_copy(update={"resources": ()})
    async with provider(monkeypatch, []) as sent:
        response = build_response(await run_recovery(run_for(backend), backend, StrandsPlanner()))
    assert not sent and not backend.validated
    assert response.status == "no_feasible_plan" and "venue" in response.unresolved_reason


@pytest.mark.asyncio
async def test_provider_access_error_does_not_trigger_a_correction(monkeypatch):
    backend = RecordingBackend()
    async with provider(monkeypatch, [401]) as sent:
        run = await run_recovery(run_for(backend), backend, StrandsPlanner())
    assert isinstance(run.error, ModelUnavailable) and len(sent) == 1 and run.model_corrections == 0


@pytest.mark.asyncio
async def test_replay_explanation_preserves_nonzero_delay_and_distinct_statuses(monkeypatch):
    backend = RecordingBackend()
    async with provider(monkeypatch, [GOOD]) as sent:
        run = await run_recovery(run_for(backend), backend, StrandsPlanner())
    assert len(sent) == 1
    assert "Schedule delay: 20 minutes." in build_response(run).recommendation_explanation
    replay = run.best.replay.model_copy(update={"remaining_failures": ("service_gate", "delivery_point"),
                                             "node_statuses": {"service_gate": "failed", "delivery_point": "blocked"}})
    text = explain_replay(replay)
    assert "Schedule delay: 20 minutes." in text and "1 failed, 1 blocked" in text
    assert "simulated impact from 89 to 30" in text and "INR 80,000" in text
