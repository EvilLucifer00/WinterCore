import asyncio
import hashlib
import json
import logging
from collections.abc import Awaitable, Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from time import monotonic
from typing import Protocol
from uuid import uuid4

from app.backend import BackendProtocol, load_context
from app.config import Settings
from app.errors import BackendContractError, ExecutionLimitExceeded, ServiceError
from app.schemas import (
    Actions,
    AttemptRecord,
    CandidateProposal,
    ExecutionStep,
    FrozenSnapshot,
    OptimizationRequest,
    OptimizationResult,
    PlanRequest,
    RecoveryRequest,
    ReplayResult,
    ValidationResult,
    Violation,
)

logger = logging.getLogger("seasonforge.agent")


def signature(actions: Actions) -> str:
    payload = [action.model_dump(mode="json") for action in actions]
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


@dataclass
class Run:
    request: RecoveryRequest
    settings: Settings
    request_id: str = field(default_factory=lambda: uuid4().hex)
    execution_id: str = field(default_factory=lambda: f"exec_{uuid4().hex}")
    started: float = field(default_factory=monotonic)
    attempt: int = 0
    model_calls: int = 0
    tool_calls: int = 0
    steps: list[ExecutionStep] = field(default_factory=list)
    attempts: list[AttemptRecord] = field(default_factory=list)
    snapshot: FrozenSnapshot | None = None
    error: ServiceError | None = None
    reason: str = "attempt_limit_reached"
    unresolved_reason: str | None = None
    best: AttemptRecord | None = None
    recommendation_explanation: str | None = None

    def remaining(self) -> float:
        return self.started + self.settings.agent_timeout_seconds - monotonic()

    def check_deadline(self):
        if self.remaining() <= 0:
            raise TimeoutError

    def use_tool(self, reserve: int = 0):
        self.check_deadline()
        if self.tool_calls >= self.settings.max_tool_calls - reserve:
            raise ExecutionLimitExceeded
        self.tool_calls += 1

    def use_model(self):
        self.check_deadline()
        if self.model_calls >= self.settings.max_model_calls:
            raise ExecutionLimitExceeded
        self.model_calls += 1

    @contextmanager
    def track(self, operation: str, candidate_id: str | None = None):
        start = monotonic()
        outcome = {"status": "success"}
        try:
            yield outcome
        except asyncio.CancelledError:
            outcome["status"] = "cancelled"
            raise
        except ExecutionLimitExceeded:
            outcome["status"] = "rejected"
            raise
        except Exception:
            outcome["status"] = "error"
            raise
        finally:
            step = ExecutionStep(
                sequence=len(self.steps) + 1,
                operation=operation,
                status=outcome["status"],
                duration_ms=int((monotonic() - start) * 1000),
                attempt=self.attempt or None,
                candidate_id=candidate_id,
            )
            self.steps.append(step)
            self.log(step.model_dump() | {k: v for k, v in outcome.items() if k != "status"})

    def log(self, fields: dict):
        logger.log(
            logging.ERROR if fields.get("status") == "error" else logging.INFO,
            "%s",
            json.dumps(
                {
                    "timestamp": datetime.now(UTC).isoformat(),
                    "service": "seasonforge-agent",
                    "execution_id": self.execution_id,
                    "request_id": self.request_id,
                    **self.request.model_dump(exclude={"objective"}),
                    **fields,
                }
            ),
        )


class Operations:
    def __init__(self, run: Run, snapshot: FrozenSnapshot, backend: BackendProtocol):
        self.run = run
        self.snapshot = snapshot
        self.backend = backend
        self.validations: dict[str, ValidationResult] = {}
        self.replays: dict[str, ReplayResult] = {}
        self.failure: ServiceError | None = None
        self.optimization: OptimizationResult | None = None

    async def optimize(self, *, model_tool: bool = False) -> OptimizationResult:
        self.run.check_deadline()
        with self.run.track("optimize_resources") as step:
            if not model_tool:
                self.run.use_tool(reserve=2)
            if self.optimization is None:
                result = await self.backend.optimize(
                    self.snapshot.simulation_id,
                    OptimizationRequest(
                        snapshot_id=self.snapshot.snapshot_id,
                        objective=self.run.request.objective,
                    ),
                )
                if result.snapshot_id != self.snapshot.snapshot_id or any(
                    self.local_violations(candidate.actions) for candidate in result.candidates
                ):
                    raise BackendContractError
                self.optimization = result
            if self.optimization.status != "suggestions":
                step["status"] = "rejected"
                step["optimizer_status"] = self.optimization.status
            return self.optimization

    def local_violations(self, actions: Actions) -> tuple[Violation, ...]:
        if len(actions) > self.run.settings.max_actions_per_plan:
            return (Violation(type="ACTION_LIMIT_EXCEEDED"),)
        nodes = {node.id for node in self.snapshot.graph.nodes}
        resources = {resource.id for resource in self.snapshot.resources}
        violations = []
        for action in actions:
            for invalid, code in (
                (action.type not in self.snapshot.supported_actions, "UNSUPPORTED_ACTION"),
                (action.target not in nodes, "UNKNOWN_TARGET"),
                (action.resource_id not in resources, "UNKNOWN_RESOURCE"),
            ):
                if invalid:
                    violations.append(
                        Violation(
                            type=code,
                            target=action.target,
                            resource_id=action.resource_id,
                        )
                    )
        return tuple(violations)

    async def validate(
        self,
        actions: Actions,
        candidate_id: str | None = None,
        *,
        model_tool: bool = False,
    ) -> ValidationResult:
        key = signature(actions)
        self.run.check_deadline()
        if key in self.validations and not model_tool:
            return self.validations[key]
        with self.run.track("validate_recovery_plan", candidate_id) as step:
            # SDK hooks account for the tool invocation before the function runs.
            if not model_tool:
                self.run.use_tool()
            violations = self.local_violations(actions)
            if violations:
                result = ValidationResult(
                    snapshot_id=self.snapshot.snapshot_id,
                    is_feasible=False,
                    violations=violations,
                )
            elif key in self.validations:
                result = self.validations[key]
            else:
                result = await self.backend.validate_plan(
                    self.snapshot.simulation_id,
                    PlanRequest(
                        snapshot_id=self.snapshot.snapshot_id,
                        actions=actions,
                    ),
                )
                if result.snapshot_id != self.snapshot.snapshot_id:
                    raise BackendContractError
            if not result.is_feasible:
                step["status"] = "rejected"
                step["violation_types"] = [item.type for item in result.violations]
            self.validations[key] = result
            return result

    async def replay(
        self,
        actions: Actions,
        candidate_id: str | None = None,
        *,
        model_tool: bool = False,
    ) -> ReplayResult | None:
        key = signature(actions)
        self.run.check_deadline()
        if key in self.replays and not model_tool:
            return self.replays[key]
        with self.run.track("simulate_recovery", candidate_id) as step:
            if not model_tool:
                self.run.use_tool()
            validation = self.validations.get(key)
            if validation is None or not validation.is_feasible:
                step["status"] = "rejected"
                return None
            if key in self.replays:
                return self.replays[key]
            result = await self.backend.replay(
                self.snapshot.simulation_id,
                PlanRequest(
                    snapshot_id=self.snapshot.snapshot_id,
                    actions=actions,
                ),
            )
            if (
                result.snapshot_id != self.snapshot.snapshot_id
                or result.impact_before != self.snapshot.metrics_before.impact_score
                or result.cost_inr != validation.estimated_cost_inr
                or result.activation_time_minutes != validation.activation_time_minutes
            ):
                raise BackendContractError
            self.replays[key] = result
            return result


class Planner(Protocol):
    async def propose(self, operations: Operations) -> CandidateProposal: ...


def rank(record: AttemptRecord, minimize_cost: bool) -> tuple:
    replay = record.replay
    assert replay is not None
    impact_and_cost = (replay.impact_after, replay.cost_inr)
    if minimize_cost:
        impact_and_cost = impact_and_cost[::-1]
    return (*impact_and_cost, replay.activation_time_minutes, record.candidate_id)


async def run_recovery(
    run: Run,
    backend: BackendProtocol,
    planner: Planner,
    *,
    explain: Callable[[Run], Awaitable[str]] | None = None,
) -> Run:
    try:
        async with asyncio.timeout(max(0, run.remaining())):
            with run.track("get_snapshot"):
                run.use_tool()
                run.snapshot = await load_context(backend, run.request)
            baseline = run.snapshot.metrics_before.impact_score
            if baseline == 0:
                run.reason = "baseline_healthy"
                return run
            if "CHANGE_VENUE" not in run.snapshot.supported_actions:
                run.reason = "unsupported_actions"
                run.unresolved_reason = (
                    "The snapshot offers no recovery action supported by this agent."
                )
                return run

            operations = Operations(run, run.snapshot, backend)
            attempted = set()
            for attempt in range(1, run.settings.max_plan_attempts + 1):
                run.attempt = attempt
                candidate_id = f"candidate_{run.attempt:03d}"
                with run.track("propose_candidate", candidate_id):
                    run.check_deadline()
                    proposal = await planner.propose(operations)
                if proposal.status == "no_candidate":
                    run.reason = "search_exhausted"
                    run.unresolved_reason = proposal.unresolved_reason
                    break

                candidate = proposal.candidate
                assert candidate is not None
                key = signature(candidate.actions)
                record = AttemptRecord(
                    candidate_id=candidate_id,
                    status="interrupted",
                    candidate=candidate,
                    action_signature=key,
                )
                if key in attempted:
                    with run.track("check_duplicate", candidate_id) as step:
                        step["status"] = "rejected"
                    run.attempts.append(record.model_copy(update={"status": "duplicate"}))
                    continue
                attempted.add(key)
                run.attempts.append(record)
                validation = await operations.validate(candidate.actions, candidate_id)
                record = record.model_copy(
                    update={
                        "validation": validation,
                        "violations": validation.violations,
                        "status": "interrupted" if validation.is_feasible else "rejected",
                    }
                )
                run.attempts[-1] = record
                if not validation.is_feasible:
                    continue
                replay = await operations.replay(candidate.actions, candidate_id)
                assert replay is not None
                improved = replay.impact_after < baseline
                record = record.model_copy(
                    update={
                        "status": "replayed" if improved else "non_improving",
                        "replay": replay,
                        "impact_after": replay.impact_after,
                        "cost_inr": replay.cost_inr,
                    }
                )
                run.attempts[-1] = record
                minimize_cost = run.request.objective == "minimize_cost"
                if improved and (
                    run.best is None or rank(record, minimize_cost) < rank(run.best, minimize_cost)
                ):
                    run.best = record
                if replay.impact_after == 0 and not replay.remaining_failures and not minimize_cost:
                    run.reason = "goal_met"
                    break
            if explain and run.best and run.model_calls < run.settings.max_model_calls:
                try:
                    with run.track("explain_recommendation", run.best.candidate_id):
                        async with asyncio.timeout(
                            min(
                                run.remaining() / 2,
                                run.settings.backend_timeout_seconds,
                            )
                        ):
                            run.recommendation_explanation = await explain(run)
                except (TimeoutError, ServiceError):
                    pass
    except TimeoutError:
        run.reason = "timeout"
    except ExecutionLimitExceeded:
        run.reason = "execution_limit_exceeded"
    except ServiceError as exc:
        run.error = exc
        run.reason = exc.code
    finally:
        run.log(
            {
                "operation": "finish_recovery",
                "status": "error" if run.error else "finished",
                "termination_reason": run.reason,
                "duration_ms": int((monotonic() - run.started) * 1000),
                "attempts": run.attempt,
                "model_calls": run.model_calls,
                "tool_calls": run.tool_calls,
            }
        )
    return run
