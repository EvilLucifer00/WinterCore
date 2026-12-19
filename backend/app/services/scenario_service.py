"""Service filtering applicable failure scenarios for an event's graph."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import EventNotFoundError
from app.integrations.template_loader import TemplateLoader
from app.repositories.event_repository import EventRepository
from app.services.graph_service import GraphService


class ScenarioService:
    def __init__(
        self,
        event_repo: EventRepository,
        graph_service: GraphService,
        template_loader: TemplateLoader | None = None,
    ) -> None:
        self.event_repo = event_repo
        self.graph_service = graph_service
        self.template_loader = template_loader or TemplateLoader()

    def get_applicable_scenarios(self, event_id: str) -> list[dict[str, Any]]:
        event = self.event_repo.get_event_by_id(event_id)
        if event is None:
            raise EventNotFoundError(f"Event '{event_id}' not found.")

        scenarios = self.template_loader.load_scenarios(occasion=event.get("occasion"))
        graph = self.graph_service.get_graph(event_id)
        nodes = graph.get("nodes", [])
        node_ids = {n["id"] for n in nodes}

        type_fallbacks: dict[str, tuple[str, ...]] = {
            "venue_unavailable": ("venue",),
            "winter_rainfall": ("venue",),
            "power_failure": ("power", "resource"),
            "vendor_cancellation": ("vendor", "food"),
            "merchandise_shortage": ("merchandise",),
            "cold_wave": ("winter_prep", "power"),
            "visitor_surge": ("audience", "venue"),
            "dense_fog": ("transportation", "vendor"),
            "transportation_delay": ("transportation", "vendor"),
            "volunteer_shortage": ("staffing", "audience"),
        }

        adapted: list[dict[str, Any]] = []
        for sc in scenarios:
            item = dict(sc)
            default_target = item.get("default_target_node")
            if default_target not in node_ids and nodes:
                wanted = type_fallbacks.get(item.get("id", ""), ())
                replacement = next((n["id"] for n in nodes if n.get("type") in wanted), nodes[0]["id"])
                item["default_target_node"] = replacement
            adapted.append(item)
        return adapted
