"""Failure simulation execution, batch stress-testing, logs, and history endpoints."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import ServiceContainer, get_container
from app.core.workspace import (
    can_read_event,
    get_workspace_id,
    require_event_read,
    require_simulation_read,
)
from app.schemas.simulation import (
    BatchSimulationRequest,
    BatchSimulationResponse,
    SimulationHistoryItem,
    SimulationLogEntry,
    SimulationRequest,
    SimulationResult,
)

router = APIRouter(tags=["simulations"])


@router.post("/simulations", response_model=SimulationResult)
async def run_simulation(
    payload: SimulationRequest,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_event_read(container.event_repo, payload.event_id, workspace_id)
    return container.simulation_service.run_single_simulation(
        event_id=payload.event_id,
        scenario_payload=payload.scenario.model_dump(),
    )


@router.post("/simulations/batch", response_model=BatchSimulationResponse)
async def run_batch_simulation(
    payload: BatchSimulationRequest,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_event_read(container.event_repo, payload.event_id, workspace_id)
    return container.simulation_service.run_batch(
        event_id=payload.event_id,
        scenario_ids=payload.scenario_ids,
    )


@router.get("/simulations", response_model=list[SimulationHistoryItem])
async def list_all_simulations(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> list[dict[str, Any]]:
    history = container.simulation_service.list_history()
    if workspace_id is not None:
        filtered = []
        for item in history:
            ev = container.event_repo.get_event_by_id(item["event_id"])
            if ev is not None and can_read_event(ev, workspace_id):
                filtered.append(item)
        history = filtered
    return history[offset : offset + limit]


@router.get("/simulations/{simulation_id}", response_model=SimulationResult)
async def get_simulation(
    simulation_id: str,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    return require_simulation_read(
        container.simulation_repo, container.event_repo, simulation_id, workspace_id
    )


@router.get("/simulations/{simulation_id}/logs", response_model=list[SimulationLogEntry])
async def get_simulation_logs(
    simulation_id: str,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> list[dict[str, Any]]:
    require_simulation_read(
        container.simulation_repo, container.event_repo, simulation_id, workspace_id
    )
    return container.simulation_service.get_simulation_logs(simulation_id)


@router.get("/events/{event_id}/simulations", response_model=list[SimulationHistoryItem])
async def get_event_simulation_history(
    event_id: str,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> list[dict[str, Any]]:
    require_event_read(container.event_repo, event_id, workspace_id)
    history = container.simulation_service.list_history(event_id=event_id)
    return history[offset : offset + limit]
