"""Occasion template and scenario endpoints."""

from typing import Any

from fastapi import APIRouter, Depends

from app.api.dependencies import ServiceContainer, get_container
from app.schemas.scenario import ScenarioDefinition
from app.schemas.template import OccasionTemplate

router = APIRouter(prefix="/templates", tags=["templates"])


@router.get("", response_model=list[OccasionTemplate])
async def list_templates(
    container: ServiceContainer = Depends(get_container),
) -> list[dict[str, Any]]:
    return container.template_service.list_templates()


@router.get("/{occasion}", response_model=OccasionTemplate)
async def get_template(
    occasion: str,
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    return container.template_service.get_template(occasion)


@router.get("/{occasion}/scenarios", response_model=list[ScenarioDefinition])
async def get_template_scenarios(
    occasion: str,
    container: ServiceContainer = Depends(get_container),
) -> list[dict[str, Any]]:
    return container.template_service.get_scenarios_for_occasion(occasion)
