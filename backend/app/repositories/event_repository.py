"""Event repository (thread-safe in-memory store with PostgreSQL-ready interface)."""

from __future__ import annotations

import copy
from threading import RLock
from typing import Any, Optional

from app.utils.datetime_utils import utc_now_iso
from app.utils.id_generator import generate_id


class EventRepository:
    """Stores and retrieves event configurations."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._events: dict[str, dict[str, Any]] = {}

    def create_event(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            event_id = payload.get("id") or generate_id("evt")
            event = copy.deepcopy(payload)
            event["id"] = event_id
            event.setdefault("status", "draft")
            event.setdefault("created_at", utc_now_iso())
            event.setdefault("arrangements", [])
            event.setdefault("resources", [])
            event.setdefault("dependencies", [])
            self._events[event_id] = event
            return copy.deepcopy(event)

    def get_event_by_id(self, event_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            event = self._events.get(event_id)
            return copy.deepcopy(event) if event is not None else None

    def list_events(self) -> list[dict[str, Any]]:
        with self._lock:
            return [copy.deepcopy(ev) for ev in self._events.values()]

    def update_event(self, event_id: str, updates: dict[str, Any]) -> Optional[dict[str, Any]]:
        with self._lock:
            existing = self._events.get(event_id)
            if existing is None:
                return None
            for key, value in updates.items():
                if value is not None:
                    existing[key] = copy.deepcopy(value)
            return copy.deepcopy(existing)

    def delete_event(self, event_id: str) -> bool:
        with self._lock:
            return self._events.pop(event_id, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._events.clear()
