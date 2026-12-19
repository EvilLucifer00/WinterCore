"""Event configuration CRUD endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.dependencies import ServiceContainer, get_container
from app.schemas.event import EventCreate, EventResponse, EventUpdate

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    payload: EventCreate,
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    return container.event_service.create_event(payload.model_dump())


@router.get("", response_model=list[EventResponse])
async def list_events(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    container: ServiceContainer = Depends(get_container),
) -> list[dict[str, Any]]:
    events = container.event_service.list_events()
    return events[offset : offset + limit]


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: str,
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    return container.event_service.get_event(event_id)


@router.patch("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: str,
    payload: EventUpdate,
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    return container.event_service.update_event(
        event_id, payload.model_dump(exclude_unset=True)
    )


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(
    event_id: str,
    container: ServiceContainer = Depends(get_container),
) -> Response:
    container.event_service.delete_event(event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
