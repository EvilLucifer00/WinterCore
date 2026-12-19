import asyncio
import json
from pathlib import Path
from typing import Protocol
from urllib.parse import quote
from uuid import uuid4

import httpx
from pydantic import ValidationError

from app.errors import (
    BackendContractError,
    BackendUnavailable,
    SimulationNotFound,
    SnapshotMismatch,
)
from app.schemas import (
    CandidatePlan,
    ChangeVenue,
    FrozenSnapshot,
    OptimizationRequest,
    OptimizationResult,
    PlanRequest,
    RecoveryRequest,
    ReplayResult,
    ValidationResult,
    Violation,
)

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


class BackendProtocol(Protocol):
    async def get_snapshot(self, simulation_id: str) -> FrozenSnapshot: ...

    async def validate_plan(self, simulation_id: str, plan: PlanRequest) -> ValidationResult: ...

    async def replay(self, simulation_id: str, plan: PlanRequest) -> ReplayResult: ...

    async def optimize(
        self,
        simulation_id: str,
        request: OptimizationRequest,
    ) -> OptimizationResult: ...


class HTTPBackend:
    def __init__(
        self, client: httpx.AsyncClient, execution_id: str, request_id: str, timeout: float
    ):
        self.client = client
        self.headers = {
            "X-Request-ID": request_id,
            "X-Execution-ID": execution_id,
            "X-Recovery-Contract": "agent-v1",
        }
        self.timeout = timeout

    async def _request(self, method, simulation_id, operation, schema, plan=None):
        # Dot segments can be normalized by clients or reverse proxies.
        if simulation_id in {".", ".."} or any(c in simulation_id for c in "/\\"):
            raise SimulationNotFound
        path = f"simulations/{quote(simulation_id, safe='')}/{operation}"
        payload = {"json": plan.model_dump(mode="json")} if plan else {}
        try:
            async with asyncio.timeout(self.timeout):
                async with self.client.stream(
                    method,
                    path,
                    headers=self.headers,
                    **payload,
                ) as response:
                    if response.status_code == 404 and operation == "snapshot":
                        # Read a stable error code so an absent route is never a missing simulation.
                        body = bytearray()
                        async for chunk in response.aiter_bytes():
                            body.extend(chunk)
                            if len(body) > 8192:
                                raise BackendUnavailable
                        try:
                            error = json.loads(body)
                        except (ValueError, UnicodeError):
                            raise BackendUnavailable from None
                        if isinstance(error, dict) and any(
                            (isinstance(detail, dict) and detail.get("code") == "simulation_not_found")
                            or detail == "SIMULATION_NOT_FOUND"
                            for detail in (error, error.get("error"), error.get("detail"))
                        ):
                            raise SimulationNotFound
                        raise BackendUnavailable
                    if response.status_code == 409:
                        raise SnapshotMismatch
                    if operation == "optimize" and response.status_code in {404, 405, 501}:
                        return OptimizationResult(
                            snapshot_id=plan.snapshot_id, status="unavailable"
                        )
                    if response.status_code >= 500 or response.status_code in {404, 408, 429}:
                        raise BackendUnavailable
                    if response.status_code != 200:
                        raise BackendContractError
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        body.extend(chunk)
                        if len(body) > 1_048_576:
                            raise BackendContractError
                    return schema.model_validate_json(body)
        except (httpx.RequestError, TimeoutError) as exc:
            raise BackendUnavailable from exc
        except ValidationError as exc:
            raise BackendContractError from exc

    async def get_snapshot(self, simulation_id: str) -> FrozenSnapshot:
        try:
            return await self._request("GET", simulation_id, "snapshot", FrozenSnapshot)
        except BackendUnavailable as exc:
            if not isinstance(exc.__cause__, httpx.TransportError):
                raise
            return await self._request("GET", simulation_id, "snapshot", FrozenSnapshot)

    async def validate_plan(self, simulation_id: str, plan: PlanRequest) -> ValidationResult:
        return await self._request("POST", simulation_id, "validate-plan", ValidationResult, plan)

    async def replay(self, simulation_id: str, plan: PlanRequest) -> ReplayResult:
        return await self._request("POST", simulation_id, "replay", ReplayResult, plan)

    async def optimize(
        self,
        simulation_id: str,
        request: OptimizationRequest,
    ) -> OptimizationResult:
        try:
            return await self._request(
                "POST", simulation_id, "optimize", OptimizationResult, request
            )
        except BackendUnavailable:
            return OptimizationResult(snapshot_id=request.snapshot_id, status="unavailable")


class MockBackend:
    def __init__(self, simulation_id: str = "sim_001"):
        scenario = "wedding" if simulation_id == "sim_002" else "concert"
        self._snapshot = FrozenSnapshot.model_validate_json(
            (FIXTURES / f"{scenario}_snapshot.json").read_bytes()
        )
        self._replay = ReplayResult.model_validate_json(
            (FIXTURES / f"{scenario}_replay.json").read_bytes()
        )
        self._alternate = (
            ReplayResult.model_validate_json(
                (FIXTURES / "wedding_alternate_replay.json").read_bytes()
            )
            if scenario == "wedding"
            else None
        )

    async def get_snapshot(self, simulation_id: str) -> FrozenSnapshot:
        if simulation_id != self._snapshot.simulation_id:
            raise SimulationNotFound
        return self._snapshot.model_copy(deep=True)

    async def validate_plan(self, simulation_id: str, plan: PlanRequest) -> ValidationResult:
        snapshot = await self.get_snapshot(simulation_id)
        if snapshot.snapshot_id != plan.snapshot_id:
            raise SnapshotMismatch
        violations = []
        resources = {resource.id: resource for resource in snapshot.resources}
        cost, duration = 0, 0
        targets, allocated = set(), set()

        for action in plan.actions:
            resource = resources.get(action.resource_id)
            fields = {"target": action.target, "resource_id": action.resource_id}
            if action.type not in snapshot.supported_actions:
                violations.append(Violation(type="UNSUPPORTED_ACTION", **fields))
                continue
            if resource is None:
                violations.append(Violation(type="UNKNOWN_RESOURCE", **fields))
                continue
            if action.target in targets or resource.id in allocated:
                violations.append(Violation(type="DUPLICATE_ALLOCATION", **fields))
                continue
            targets.add(action.target)
            allocated.add(resource.id)
            cost += resource.activation_cost_inr
            duration = max(duration, resource.activation_time_minutes)
            if (
                not resource.available
                or resource.type != "venue"
                or (
                    action.target != resource.backup_for
                    or not set(snapshot.failure.directly_affected).issubset(resource.suitable_for)
                )
            ):
                violations.append(Violation(type="INCOMPATIBLE_RESOURCE", **fields))
            required = max(action.allocated_attendees, snapshot.event.expected_attendees)
            if required > resource.capacity:
                violations.append(
                    Violation(
                        type="INSUFFICIENT_CAPACITY",
                        required=required,
                        available=resource.capacity,
                        shortage=required - resource.capacity,
                        **fields,
                    )
                )
            if action.allocated_attendees != snapshot.event.expected_attendees:
                violations.append(Violation(type="ALLOCATION_MISMATCH", **fields))
        if cost > snapshot.event.emergency_budget_inr:
            violations.append(Violation(type="BUDGET_EXCEEDED"))
        if duration > snapshot.event.time_until_event_minutes:
            violations.append(Violation(type="DEADLINE_EXCEEDED"))
        return ValidationResult(
            snapshot_id=plan.snapshot_id,
            is_feasible=not violations,
            estimated_cost_inr=cost,
            activation_time_minutes=duration,
            violations=violations,
        )

    async def replay(self, simulation_id: str, plan: PlanRequest) -> ReplayResult:
        validation = await self.validate_plan(simulation_id, plan)
        if not validation.is_feasible:
            raise BackendContractError
        if len(plan.actions) != 1:
            raise BackendUnavailable
        results = {"indoor_backup_b": self._replay, "indoor_backup_a": self._alternate}
        result = results.get(plan.actions[0].resource_id)
        if result is None:
            raise BackendUnavailable
        return result.model_copy(deep=True, update={"replay_id": f"replay_{uuid4().hex}"})

    async def optimize(
        self,
        simulation_id: str,
        request: OptimizationRequest,
    ) -> OptimizationResult:
        snapshot = await self.get_snapshot(simulation_id)
        if snapshot.snapshot_id != request.snapshot_id:
            raise SnapshotMismatch
        candidates = []
        attendees = snapshot.event.expected_attendees
        if attendees:
            for resource in snapshot.resources:
                action = ChangeVenue(
                    type="CHANGE_VENUE",
                    target=snapshot.failure.root_cause,
                    resource_id=resource.id,
                    allocated_attendees=attendees,
                )
                plan = PlanRequest(snapshot_id=snapshot.snapshot_id, actions=(action,))
                if (await self.validate_plan(simulation_id, plan)).is_feasible:
                    candidates.append(
                        (
                            resource.activation_cost_inr,
                            CandidatePlan(
                                title=f"Activate {resource.id}"[:120],
                                summary="Move the simulated event to this configured backup venue.",
                                actions=(action,),
                            ),
                        )
                    )
        if request.objective == "minimize_cost":
            candidates.sort(key=lambda entry: entry[0])
        return OptimizationResult(
            snapshot_id=snapshot.snapshot_id,
            status="suggestions" if candidates else "infeasible",
            candidates=tuple(candidate for _, candidate in candidates[:10]),
        )


async def load_context(backend: BackendProtocol, request: RecoveryRequest) -> FrozenSnapshot:
    snapshot = await backend.get_snapshot(request.simulation_id)
    if (snapshot.event_id, snapshot.simulation_id, snapshot.snapshot_id) != (
        request.event_id,
        request.simulation_id,
        request.snapshot_id,
    ):
        raise SnapshotMismatch
    return snapshot
