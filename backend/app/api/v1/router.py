"""Aggregate all API v1 routers."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    events,
    graphs,
    health,
    recovery,
    reports,
    scenarios,
    simulations,
    templates,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(templates.router)
api_v1_router.include_router(events.router)
api_v1_router.include_router(graphs.router)
api_v1_router.include_router(scenarios.router)
api_v1_router.include_router(simulations.router)
api_v1_router.include_router(recovery.router)
api_v1_router.include_router(reports.router)
