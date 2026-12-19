"""Dependency graph repository storing serialized graphs per event."""

from __future__ import annotations

import copy
from threading import RLock
from typing import Any, Optional


class GraphRepository:
    """Stores and retrieves DependencyGraph payloads keyed by event_id."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._graphs: dict[str, dict[str, Any]] = {}

    def save_graph(self, event_id: str, graph_data: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            stored = copy.deepcopy(graph_data)
            stored["event_id"] = event_id
            self._graphs[event_id] = stored
            return copy.deepcopy(stored)

    def get_graph(self, event_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            graph = self._graphs.get(event_id)
            return copy.deepcopy(graph) if graph is not None else None

    def delete_graph(self, event_id: str) -> bool:
        with self._lock:
            return self._graphs.pop(event_id, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._graphs.clear()
