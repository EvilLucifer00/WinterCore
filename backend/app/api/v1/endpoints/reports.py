"""Preventive resilience report endpoint."""

from typing import Any

from fastapi import APIRouter, Depends

from app.api.dependencies import ServiceContainer, get_container
from app.schemas.report import ResilienceReport

router = APIRouter(prefix="/simulations", tags=["reports"])


@router.get("/{simulation_id}/report", response_model=ResilienceReport)
async def get_report(
    simulation_id: str,
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    return await container.report_service.generate_report(simulation_id)
