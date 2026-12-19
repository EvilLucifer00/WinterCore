"""Recovery plan and preventive report repository."""

from __future__ import annotations

import copy
from threading import RLock
from typing import Any, Optional


class RecoveryRepository:
    """Stores recovery evaluations and generated resilience reports per simulation."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._recoveries: dict[str, dict[str, Any]] = {}
        self._reports: dict[str, dict[str, Any]] = {}

    def save_recovery_plan(self, simulation_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            stored = copy.deepcopy(payload)
            stored["simulation_id"] = simulation_id
            self._recoveries[simulation_id] = stored
            return copy.deepcopy(stored)

    def get_recovery_plan(self, simulation_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            rec = self._recoveries.get(simulation_id)
            return copy.deepcopy(rec) if rec is not None else None

    def save_report(self, simulation_id: str, report: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            stored = copy.deepcopy(report)
            self._reports[simulation_id] = stored
            return copy.deepcopy(stored)

    def get_report(self, simulation_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            rep = self._reports.get(simulation_id)
            return copy.deepcopy(rep) if rep is not None else None

    def clear(self) -> None:
        with self._lock:
            self._recoveries.clear()
            self._reports.clear()
