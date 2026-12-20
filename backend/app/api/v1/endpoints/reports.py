"""Preventive resilience report endpoint."""

from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.api.dependencies import ServiceContainer, get_container
from app.core.workspace import get_workspace_id, require_simulation_read
from app.schemas.report import ResilienceReport

router = APIRouter(prefix="/simulations", tags=["reports"])


@router.get("/{simulation_id}/report", response_model=ResilienceReport)
async def get_report(
    simulation_id: str,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_simulation_read(
        container.simulation_repo, container.event_repo, simulation_id, workspace_id
    )
    return await container.report_service.generate_report(simulation_id)
