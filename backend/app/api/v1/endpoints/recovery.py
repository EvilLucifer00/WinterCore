"""Recovery planning, constraint validation, OR-Tools optimization, replay, and comparison APIs."""

from typing import Any, Optional

from fastapi import APIRouter, Body, Depends

from app.api.dependencies import ServiceContainer, get_container
from app.core.workspace import get_workspace_id, require_simulation_read
from app.schemas.constraint import ValidationResult
from app.schemas.recovery import (
    OptimizeRequest,
    OptimizeResponse,
    RecoveryComparison,
    RecoveryReplayRequest,
    RecoveryResponse,
    RecoveryValidationRequest,
)

router = APIRouter(prefix="/simulations", tags=["recovery"])


@router.post("/{simulation_id}/recovery", response_model=RecoveryResponse)
async def request_recovery(
    simulation_id: str,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_simulation_read(
        container.simulation_repo, container.event_repo, simulation_id, workspace_id
    )
    return await container.recovery_service.generate_recovery(simulation_id)


@router.post("/{simulation_id}/validate-plan", response_model=ValidationResult)
async def validate_recovery_plan_endpoint(
    simulation_id: str,
    payload: RecoveryValidationRequest,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_simulation_read(
        container.simulation_repo, container.event_repo, simulation_id, workspace_id
    )
    return container.recovery_service.validate_plan(
        simulation_id=simulation_id,
        actions=[a.model_dump() for a in payload.actions],
        snapshot_id=payload.snapshot_id,
    )


@router.post("/{simulation_id}/optimize", response_model=OptimizeResponse)
async def optimize_recovery_resources(
    simulation_id: str,
    payload: Optional[OptimizeRequest] = Body(default=None),
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_simulation_read(
        container.simulation_repo, container.event_repo, simulation_id, workspace_id
    )
    req = payload or OptimizeRequest()
    return container.recovery_service.optimize_resources(
        simulation_id=simulation_id,
        budget_inr=req.budget_inr,
        required_capacity=req.required_capacity,
        max_activation_time_minutes=req.max_activation_time_minutes,
        candidate_resource_ids=req.candidate_resource_ids,
        allow_split_sessions=req.allow_split_sessions,
        snapshot_id=req.snapshot_id,
    )


@router.post("/{simulation_id}/replay")
async def replay_recovery(
    simulation_id: str,
    payload: Optional[RecoveryReplayRequest] = Body(default=None),
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_simulation_read(
        container.simulation_repo, container.event_repo, simulation_id, workspace_id
    )
    actions = [a.model_dump() for a in payload.actions] if payload and payload.actions else None
    plan_id = payload.plan_id if payload else None
    snapshot_id = payload.snapshot_id if payload else None
    return await container.recovery_service.replay_recovery(
        simulation_id=simulation_id,
        actions=actions,
        plan_id=plan_id,
        snapshot_id=snapshot_id,
    )


@router.get("/{simulation_id}/comparison", response_model=RecoveryComparison)
async def get_comparison(
    simulation_id: str,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_simulation_read(
        container.simulation_repo, container.event_repo, simulation_id, workspace_id
    )
    return await container.recovery_service.get_comparison(simulation_id)
