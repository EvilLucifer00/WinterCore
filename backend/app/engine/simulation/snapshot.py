"""Immutable snapshot creation and cloning for branching recovery evaluations."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any

from app.engine.simulation.state import SimulationState
from app.utils.datetime_utils import utc_now_iso
from app.utils.id_generator import generate_id


@dataclass
class SimulationSnapshot:
    snapshot_id: str
    simulation_id: str
    event_id: str
    created_at: str
    state: SimulationState
    metadata: dict[str, Any]


def clone_state(state: SimulationState) -> SimulationState:
    """Return a deep, fully independent copy of a SimulationState."""
    return copy.deepcopy(state)


def create_snapshot(
    state: SimulationState,
    simulation_id: str = "",
    snapshot_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> SimulationSnapshot:
    """Capture an immutable deep-copied snapshot of the given state."""
    return SimulationSnapshot(
        snapshot_id=snapshot_id or generate_id("snap"),
        simulation_id=simulation_id,
        event_id=state.event_id,
        created_at=utc_now_iso(),
        state=clone_state(state),
        metadata=copy.deepcopy(metadata or {}),
    )


def restore_snapshot(snapshot: SimulationSnapshot) -> SimulationState:
    """Return an independent working clone without mutating the stored snapshot."""
    return clone_state(snapshot.state)
