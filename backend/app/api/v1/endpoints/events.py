"""Event configuration CRUD endpoints."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.dependencies import ServiceContainer, get_container
from app.core.workspace import (
    can_read_event,
    get_workspace_id,
    require_event_read,
    require_event_write,
)
from app.schemas.event import EventCreate, EventResponse, EventUpdate

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    payload: EventCreate,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    data = payload.model_dump()
    if workspace_id is not None:
        data["owner_id"] = workspace_id
    return container.event_service.create_event(data)


@router.get("", response_model=list[EventResponse])
async def list_events(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> list[dict[str, Any]]:
    events = [
        ev for ev in container.event_service.list_events() if can_read_event(ev, workspace_id)
    ]
    return events[offset : offset + limit]


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: str,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    return require_event_read(container.event_repo, event_id, workspace_id)


@router.patch("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: str,
    payload: EventUpdate,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_event_write(container.event_repo, event_id, workspace_id)
    return container.event_service.update_event(
        event_id, payload.model_dump(exclude_unset=True)
    )


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(
    event_id: str,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> Response:
    require_event_write(container.event_repo, event_id, workspace_id)
    container.event_service.delete_event(event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
