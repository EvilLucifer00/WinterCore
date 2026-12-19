"""Event configuration CRUD service."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import EventNotFoundError
from app.repositories.event_repository import EventRepository
from app.repositories.graph_repository import GraphRepository


class EventService:
    def __init__(
        self,
        event_repo: EventRepository,
        graph_repo: GraphRepository,
    ) -> None:
        self.event_repo = event_repo
        self.graph_repo = graph_repo

    def list_events(self) -> list[dict[str, Any]]:
        return self.event_repo.list_events()

    def get_event(self, event_id: str) -> dict[str, Any]:
        event = self.event_repo.get_event_by_id(event_id)
        if event is None:
            raise EventNotFoundError(f"Event '{event_id}' not found.")
        return event

    def create_event(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.event_repo.create_event(payload)

    def update_event(self, event_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        updated = self.event_repo.update_event(event_id, updates)
        if updated is None:
            raise EventNotFoundError(f"Event '{event_id}' not found.")
        return updated

    def delete_event(self, event_id: str) -> None:
        deleted = self.event_repo.delete_event(event_id)
        if not deleted:
            raise EventNotFoundError(f"Event '{event_id}' not found.")
        self.graph_repo.delete_graph(event_id)
