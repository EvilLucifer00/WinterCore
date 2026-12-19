"""Structured simulation event logger for UI timelines and debugging."""

from __future__ import annotations

from typing import Any, Optional

from app.utils.datetime_utils import format_clock_time


class SimulationEventLogger:
    """Appends sequential simulation log records matching frontend & backend contracts."""

    def __init__(self, simulation_id: str) -> None:
        self.simulation_id = simulation_id
        self.entries: list[dict[str, Any]] = []
        self._sequence = 1

    def log(
        self,
        phase: str,
        message: str,
        node_id: Optional[str] = None,
        status: Optional[str] = None,
        edge_ids: Optional[list[str]] = None,
        event_type: Optional[str] = None,
        cause: Optional[str] = None,
        previous_status: Optional[str] = None,
        current_status: Optional[str] = None,
    ) -> dict[str, Any]:
        seq = self._sequence
        self._sequence += 1
        entry: dict[str, Any] = {
            "simulation_id": self.simulation_id,
            "step": seq,
            "sequence": seq,
            "timestamp": format_clock_time(seconds_offset=min(59, seq * 3 + 2)),
            "phase": phase,
            "node_id": node_id,
            "status": status,
            "edge_ids": list(edge_ids or []),
            "message": message,
            "event_type": event_type or phase.upper(),
            "cause": cause,
            "previous_status": previous_status,
            "current_status": current_status or status,
        }
        self.entries.append(entry)
        return entry
