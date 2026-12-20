"""Dependency graph generation, retrieval, update, and validation endpoints."""

from typing import Any, Optional

from fastapi import APIRouter, Body, Depends

from app.api.dependencies import ServiceContainer, get_container
from app.core.workspace import (
    get_workspace_id,
    require_event_read,
    require_event_write,
)
from app.schemas.graph import DependencyGraph, GraphValidationResult

router = APIRouter(prefix="/events", tags=["graphs"])


@router.post("/{event_id}/graph", response_model=DependencyGraph)
async def generate_graph(
    event_id: str,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_event_read(container.event_repo, event_id, workspace_id)
    return container.graph_service.generate_graph(event_id)


@router.get("/{event_id}/graph", response_model=DependencyGraph)
async def get_graph(
    event_id: str,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_event_read(container.event_repo, event_id, workspace_id)
    return container.graph_service.get_graph(event_id)


@router.put("/{event_id}/graph", response_model=DependencyGraph)
async def update_graph(
    event_id: str,
    payload: DependencyGraph,
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_event_write(container.event_repo, event_id, workspace_id)
    return container.graph_service.update_graph(event_id, payload.model_dump())


@router.post("/{event_id}/graph/validate", response_model=GraphValidationResult)
async def validate_graph_endpoint(
    event_id: str,
    payload: Optional[DependencyGraph] = Body(default=None),
    workspace_id: Optional[str] = Depends(get_workspace_id),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    require_event_read(container.event_repo, event_id, workspace_id)
    graph_data = payload.model_dump() if payload is not None else None
    return container.graph_service.validate_graph_payload(event_id, graph_data)
