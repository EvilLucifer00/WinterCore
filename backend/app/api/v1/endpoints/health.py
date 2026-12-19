"""Health, readiness, and metrics endpoints."""

from fastapi import APIRouter, HTTPException, status

from app.core.config import get_settings
from app.observability.metrics import get_metrics_snapshot
from app.schemas.common import HealthResponse, ReadinessResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        storage_backend=settings.storage_backend,
        environment=settings.environment,
    )


@router.get("/ready", response_model=ReadinessResponse)
async def readiness_check() -> ReadinessResponse:
    settings = get_settings()
    checks = {
        "api": "ready",
        "simulation_engine": "ready",
        "storage": f"{settings.storage_backend}:ready",
    }
    return ReadinessResponse(ready=True, checks=checks)


@router.get("/metrics")
async def metrics() -> dict[str, object]:
    settings = get_settings()
    if settings.is_production and not settings.enable_metrics_endpoint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Metrics endpoint disabled in production.",
        )
    return get_metrics_snapshot()
