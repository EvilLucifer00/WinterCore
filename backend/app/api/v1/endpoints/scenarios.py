"""Applicable failure scenario listing endpoint for events."""

from typing import Any

from fastapi import APIRouter, Depends

from app.api.dependencies import ServiceContainer, get_container
from app.schemas.scenario import ScenarioDefinition

router = APIRouter(prefix="/events", tags=["scenarios"])


@router.get("/{event_id}/scenarios", response_model=list[ScenarioDefinition])
async def get_event_scenarios(
    event_id: str,
    container: ServiceContainer = Depends(get_container),
) -> list[dict[str, Any]]:
    return container.scenario_service.get_applicable_scenarios(event_id)
