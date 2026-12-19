"""Simulation results, logs, and immutable snapshot repository."""

from __future__ import annotations

import copy
from threading import RLock
from typing import Any, Optional

from app.engine.simulation.snapshot import SimulationSnapshot


class SimulationRepository:
    """Stores simulation results, execution history, and immutable snapshots."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._simulations: dict[str, dict[str, Any]] = {}
        self._order: list[str] = []
        self._snapshots: dict[str, SimulationSnapshot] = {}

    def save_simulation(
        self,
        result: dict[str, Any],
        snapshot: Optional[SimulationSnapshot] = None,
    ) -> dict[str, Any]:
        with self._lock:
            sim_id = result["simulation_id"]
            self._simulations[sim_id] = copy.deepcopy(result)
            if sim_id in self._order:
                self._order.remove(sim_id)
            self._order.insert(0, sim_id)
            if snapshot is not None:
                self._snapshots[snapshot.snapshot_id] = snapshot
            return copy.deepcopy(result)

    def get_simulation(self, simulation_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            sim = self._simulations.get(simulation_id)
            return copy.deepcopy(sim) if sim is not None else None

    def get_simulation_logs(self, simulation_id: str) -> Optional[list[dict[str, Any]]]:
        with self._lock:
            sim = self._simulations.get(simulation_id)
            if sim is None:
                return None
            return copy.deepcopy(sim.get("logs", []))

    def get_simulation_history(self, event_id: Optional[str] = None) -> list[dict[str, Any]]:
        with self._lock:
            results = []
            for sim_id in self._order:
                sim = self._simulations[sim_id]
                if event_id is None or sim.get("event_id") == event_id:
                    results.append(copy.deepcopy(sim))
            return results

    def get_snapshot(self, snapshot_id: str) -> Optional[SimulationSnapshot]:
        with self._lock:
            return self._snapshots.get(snapshot_id)

    def get_snapshot_by_simulation(self, simulation_id: str) -> Optional[SimulationSnapshot]:
        with self._lock:
            sim = self._simulations.get(simulation_id)
            if sim is None:
                return None
            snap_id = sim.get("snapshot_id")
            if not snap_id:
                return None
            return self._snapshots.get(snap_id)

    def clear(self) -> None:
        with self._lock:
            self._simulations.clear()
            self._order.clear()
            self._snapshots.clear()
