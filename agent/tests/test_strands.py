import json

import pytest
from strands.models.model import Model
from test_workflow import make_run

from app.backend import MockBackend
from app.errors import ModelUnavailable
from app.planners import StrandsPlanner
from app.workflow import run_recovery


class ToolModel(Model):
    def __init__(self, calls):
        self.calls = iter(calls)
        self.rounds = 0

    def update_config(self, **model_config):
        pass

    def get_config(self):
        return {}

    def structured_output(self, *args, **kwargs):
        raise AssertionError("Expected the agent's structured output tool")

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.rounds += 1
        if self.rounds == 1:
            prompt = json.loads(messages[-1]["content"][0]["text"])
            assert prompt["apparent_single_venue_options"][0]["action"] == {
                "type": "CHANGE_VENUE",
                "target": "outdoor_venue",
                "resource_id": "indoor_backup_b",
                "allocated_attendees": 5000,
            }
        name, data = next(self.calls)
        if isinstance(data, str):
            evidence = json.loads(messages[-1]["content"][0]["text"])
            assert evidence["impact_after"] == 30
            assert evidence["actions"][0]["resource_id"] == "indoor_backup_b"
            yield {"messageStart": {"role": "assistant"}}
            yield {"contentBlockDelta": {"delta": {"text": data}, "contentBlockIndex": 0}}
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
            yield {"messageStop": {"stopReason": "end_turn"}}
            return
        tool_names = {spec["name"] for spec in tool_specs}
        if name is None:
            (name,) = tool_names - {
                "get_event_details",
                "get_failure_paths",
                "get_available_resources",
                "get_previous_attempts",
                "validate_recovery_plan",
                "simulate_recovery",
                "optimize_resources",
            }
            if "explanation" in data:
                evidence = json.loads(messages[-1]["content"][0]["text"])
                assert evidence["impact_after"] == 30
                assert evidence["actions"][0]["resource_id"] == "indoor_backup_b"
            elif "get_available_resources" in tool_names:
                assert any(
                    "indoor_backup_b" in str(content.get("toolResult", ""))
                    for message in messages
                    for content in message["content"]
                )
        assert name in tool_names
        yield {"messageStart": {"role": "assistant"}}
        yield {
            "contentBlockStart": {
                "start": {"toolUse": {"name": name, "toolUseId": f"call_{self.rounds}"}},
                "contentBlockIndex": 0,
            }
        }
        yield {
            "contentBlockDelta": {
                "delta": {"toolUse": {"input": json.dumps(data)}},
                "contentBlockIndex": 0,
            }
        }
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "tool_use"}}
        yield {
            "metadata": {
                "usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2},
                "metrics": {"latencyMs": 1},
            }
        }


PROPOSAL = {
    "status": "proposed",
    "candidate": {
        "title": "Backup B",
        "summary": "Move the concert to backup B.",
        "actions": [
            {
                "type": "CHANGE_VENUE",
                "target": "outdoor_venue",
                "resource_id": "indoor_backup_b",
                "allocated_attendees": 5000,
            }
        ],
    },
}


@pytest.mark.asyncio
async def test_provider_failure_switches_for_rest_of_recovery(monkeypatch):
    explanation = "Confirm backup B before the event. The simulated impact fell to 30."
    backup = ToolModel([
        (None, {"resource_id": "indoor_backup_b"}),
        (None, explanation),
    ])
    started = []

    def model_factory(settings, provider):
        started.append(provider)
        if provider == "bedrock":
            raise ModelUnavailable
        return backup

    monkeypatch.setattr("app.planners.create_model", model_factory)
    planner = StrandsPlanner()
    run = await run_recovery(
        make_run(fallback_model_provider="groq"), MockBackend(), planner, explain=planner.explain
    )
    assert started == ["bedrock", "groq", "groq"]
    assert run.error is None
    assert run.reason == "search_exhausted"
    assert len(run.attempts) == 1
    assert run.best.replay.impact_after == 30
    assert run.recommendation_explanation == explanation


@pytest.mark.asyncio
async def test_strands_tool_call_and_structured_proposal():
    model = ToolModel([("get_available_resources", {}), (None, PROPOSAL)])
    run = await run_recovery(
        make_run(max_plan_attempts=1),
        MockBackend(),
        StrandsPlanner(model),
    )
    assert run.error is None
    assert model.rounds == run.model_calls == 2
    assert run.tool_calls == 5
    assert run.best.replay.impact_after == 30
    assert "get_available_resources" in [step.operation for step in run.steps]


@pytest.mark.asyncio
async def test_strands_optimizer_and_explanation_use_verified_replay():
    explanation = "Confirm backup B. Replay reduced the impact to 30."
    model = ToolModel(
        [
            ("optimize_resources", {}),
            (None, PROPOSAL),
            (None, {"explanation": explanation}),
        ]
    )
    planner = StrandsPlanner(model)
    run = await run_recovery(
        make_run(max_plan_attempts=1, enable_optimizer=True),
        MockBackend(),
        planner,
        explain=planner.explain,
    )
    assert run.best.replay.impact_after == 30
    assert run.recommendation_explanation == explanation
    assert run.model_calls == 3
    assert [step.operation for step in run.steps][-1] == "explain_recommendation"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("limit", "rounds"),
    [
        ({"max_model_calls": 1}, 1),
        ({"max_tool_calls": 4}, 2),
    ],
)
async def test_strands_internal_round_limits(limit, rounds):
    model = ToolModel([("get_available_resources", {}), (None, PROPOSAL)])
    run = await run_recovery(
        make_run(max_plan_attempts=1, **limit), MockBackend(), StrandsPlanner(model)
    )
    assert run.reason == "execution_limit_exceeded"
    assert model.rounds == run.model_calls == rounds
    assert run.best is None
