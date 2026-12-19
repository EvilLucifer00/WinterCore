import asyncio

from app.backend import MockBackend
from app.config import Settings
from app.planners import MockPlanner, feedback
from app.schemas import RecoveryRequest
from app.workflow import Run, run_recovery


def make_run(**settings):
    return Run(
        RecoveryRequest(
            event_id="evt_concert_001", simulation_id="sim_001", snapshot_id="snap_001"
        ),
        Settings(_env_file=None, **({"use_mock_model": True, "use_mock_backend": True} | settings)),
    )


def test_rejection_feedback_replan_replay():
    class CheckFeedback(MockPlanner):
        async def propose(self, operations):
            if operations.run.attempt == 2:
                assert feedback(operations)[0]["violations"][0]["shortage"] == 2000
            return await super().propose(operations)

    result = asyncio.run(run_recovery(make_run(), MockBackend(), CheckFeedback()))
    assert result.error is None
    assert result.attempt == 3
    assert [record.status for record in result.attempts] == ["rejected", "replayed"]
    assert result.best.replay.impact_after == 30
    assert result.best.replay.cost_inr == 80000
    assert result.best.replay.remaining_failures == ("event_schedule",)
    assert result.best.validation.is_feasible


def test_tool_budget_reserved_for_controller():
    result = asyncio.run(run_recovery(make_run(max_tool_calls=3), MockBackend(), MockPlanner()))
    assert result.reason == "execution_limit_exceeded"
    assert result.best is None
    assert result.tool_calls <= 3
