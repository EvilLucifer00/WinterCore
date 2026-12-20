"""Applicable failure scenario listing endpoint for events."""

from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.api.dependencies import ServiceContainer, get_container
from app.core.workspace import get_workspace_id, require_event_read
from app.schemas.scenario import ScenarioDefinition

router = APIRouter(prefix="/events", tags=["scenarios"])


@router.get("/{event_id}/scenarios", response_model=list[ScenarioDefinition])
async def get_event_scenarios(
    event_id: str,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> list[dict[str, Any]]:
    require_event_read(container.event_repo, event_id, workspace_id)
    return container.scenario_service.get_applicable_scenarios(event_id)
