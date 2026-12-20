"""Lightweight per-browser workspace isolation helpers (non-auth UX scoping)."""

from __future__ import annotations

import re
from typing import Any, Optional

from app.core.exceptions import (
    EventNotFoundError,
    ForbiddenError,
    SimulationNotFoundError,
)
from app.repositories.event_repository import EventRepository
from app.repositories.simulation_repository import SimulationRepository

PUBLIC_WORKSPACE_ID = "__public__"
WORKSPACE_HEADER = "X-Workspace-ID"
_VALID_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

try:
    from fastapi import Header

    def get_workspace_id(
        x_workspace_id: Optional[str] = Header(default=None, alias=WORKSPACE_HEADER),
    ) -> Optional[str]:
        """Extract and validate the optional X-Workspace-ID header."""
        if not x_workspace_id:
            return None
        cleaned = x_workspace_id.strip()
        if not cleaned or not _VALID_ID_RE.match(cleaned):
            return None
        # Never allow clients to spoof the internal public sentinel
        if cleaned == PUBLIC_WORKSPACE_ID:
            return None
        return cleaned

except ImportError:

    def get_workspace_id(x_workspace_id: Optional[str] = None) -> Optional[str]:  # type: ignore[misc]
        """Fallback when FastAPI is unavailable (e.g., pure-engine unit tests)."""
        return None


def can_read_event(event: dict[str, Any], workspace_id: Optional[str]) -> bool:
    """Return True if workspace_id may read/simulate event (None = unrestricted internal/test caller)."""
    if workspace_id is None:
        return True
    owner_id = event.get("owner_id")
    return owner_id in (PUBLIC_WORKSPACE_ID, workspace_id)


def can_write_event(event: dict[str, Any], workspace_id: Optional[str]) -> bool:
    """Return True if workspace_id may modify or delete event."""
    if workspace_id is None:
        return True
    return event.get("owner_id") == workspace_id


def require_event_read(
    event_repo: EventRepository,
    event_id: str,
    workspace_id: Optional[str],
) -> dict[str, Any]:
    event = event_repo.get_event_by_id(event_id)
    if event is None or not can_read_event(event, workspace_id):
        raise EventNotFoundError(f"Event '{event_id}' not found.")
    return event


def require_event_write(
    event_repo: EventRepository,
    event_id: str,
    workspace_id: Optional[str],
) -> dict[str, Any]:
    event = event_repo.get_event_by_id(event_id)
    if event is None:
        raise EventNotFoundError(f"Event '{event_id}' not found.")
    if workspace_id is not None:
        owner_id = event.get("owner_id")
        if owner_id == PUBLIC_WORKSPACE_ID:
            raise ForbiddenError("The shared demo event is read-only. Create your own event to edit or delete it.")
        if owner_id != workspace_id:
            raise EventNotFoundError(f"Event '{event_id}' not found.")
    return event


def require_simulation_read(
    sim_repo: SimulationRepository,
    event_repo: EventRepository,
    simulation_id: str,
    workspace_id: Optional[str],
) -> dict[str, Any]:
    sim = sim_repo.get_simulation(simulation_id)
    if sim is None:
        raise SimulationNotFoundError(f"Simulation '{simulation_id}' not found.")
    if workspace_id is not None:
        event = event_repo.get_event_by_id(sim.get("event_id", ""))
        if event is None or not can_read_event(event, workspace_id):
            raise SimulationNotFoundError(f"Simulation '{simulation_id}' not found.")
    return sim
