"""Load occasion templates, failure scenarios, and sample events from data/ or fallback sources."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from app.core.config import get_settings

DEFAULT_SCENARIOS: list[dict[str, Any]] = [
    {
        "id": "venue_unavailable",
        "category": "Venue",
        "label": "Venue Unavailable",
        "description": "Outdoor stadium grounds closed due to sudden structural/weather advisory",
        "default_target_node": "outdoor_venue",
        "default_severity": 95,
    },
    {
        "id": "power_failure",
        "category": "Infrastructure",
        "label": "Power Failure",
        "description": "Primary grid feed trips before gates open",
        "default_target_node": "power_supply",
        "default_severity": 90,
    },
    {
        "id": "vendor_cancellation",
        "category": "Vendor",
        "label": "Vendor Cancellation",
        "description": "Primary catering or AV equipment supplier pulls out on short notice",
        "default_target_node": "equipment_vendor",
        "default_severity": 82,
    },
    {
        "id": "winter_rainfall",
        "category": "Weather",
        "label": "Winter Rainfall",
        "description": "Unseasonal winter rainstorm impacts uncovered rigging and seating",
        "default_target_node": "outdoor_venue",
        "default_severity": 85,
    },
    {
        "id": "dense_fog",
        "category": "Weather",
        "label": "Dense Fog",
        "description": "Low visibility delays artist transit, shuttles, and equipment arrival",
        "default_target_node": "equipment_vendor",
        "default_severity": 65,
    },
    {
        "id": "cold_wave",
        "category": "Weather",
        "label": "Cold Wave",
        "description": "Sudden temperature drop spikes demand on heated shelters and power",
        "default_target_node": "heated_shelter",
        "default_severity": 60,
    },
    {
        "id": "visitor_surge",
        "category": "Attendance",
        "label": "Unexpected Visitor Surge",
        "description": "Walk-up attendance exceeds seating capacity by 35%",
        "default_target_node": "audience_seating",
        "default_severity": 74,
    },
    {
        "id": "merchandise_shortage",
        "category": "Inventory",
        "label": "Merchandise Shortage",
        "description": "Limited edition merchandise stock drops below expected demand",
        "default_target_node": "merchandise_booth",
        "default_severity": 45,
    },
    {
        "id": "transportation_delay",
        "category": "Transportation",
        "label": "Transportation Delay",
        "description": "Highway bottleneck delays shuttle loop and equipment truck",
        "default_target_node": "equipment_vendor",
        "default_severity": 58,
    },
    {
        "id": "volunteer_shortage",
        "category": "Workforce",
        "label": "Volunteer Shortage",
        "description": "Gate & crowd-control volunteers unavailable due to winter transit freeze",
        "default_target_node": "audience_seating",
        "default_severity": 54,
    },
]

DEFAULT_SAMPLE_EVENTS: list[dict[str, Any]] = [
    {
        "id": "evt_001",
        "name": "Winter Solstice Music Festival 2026",
        "occasion": "concert",
        "location": "Jawaharlal Nehru Stadium Grounds, New Delhi",
        "start_datetime": "2026-12-21T18:00",
        "duration_minutes": 240,
        "expected_attendees": 5000,
        "venue_type": "outdoor",
        "budget_inr": 1000000,
        "emergency_budget_inr": 100000,
        "available_volunteers": 45,
        "time_until_event_minutes": 180,
        "description": "Flagship winter open-air concert featuring 3-stage rigging, live headliner, winter heating zones, and merchandise plaza.",
        "status": "graph_confirmed",
        "created_at": "2026-12-18T14:30:00Z",
        "arrangements": [
            {"id": "outdoor_venue", "name": "Outdoor Venue", "category": "venue", "type": "venue", "priority": "critical", "available": True, "attributes": {"capacity": 5000, "booking_cost_inr": 250000, "expected_demand": 5000}},
            {"id": "equipment_vendor", "name": "Equipment Vendor", "category": "infrastructure", "type": "vendor", "priority": "critical", "available": True, "attributes": {"booking_cost_inr": 30000}},
            {"id": "power_supply", "name": "Power Supply", "category": "power", "type": "resource", "priority": "critical", "available": True, "attributes": {"capacity": 300, "unit": "kVA", "booking_cost_inr": 35000}},
            {"id": "stage_setup", "name": "Stage Setup", "category": "infrastructure", "type": "infrastructure", "priority": "critical", "available": True, "attributes": {"capacity": 2400, "booking_cost_inr": 110000}},
            {"id": "sound_system", "name": "Sound System", "category": "infrastructure", "type": "resource", "priority": "critical", "available": True, "attributes": {"quantity": 4, "booking_cost_inr": 75000}},
            {"id": "lighting_rig", "name": "Lighting Rig", "category": "infrastructure", "type": "resource", "priority": "high", "available": True, "attributes": {"quantity": 6, "booking_cost_inr": 55000}},
            {"id": "artist_lineup", "name": "Artist Lineup", "category": "entertainment", "type": "vendor", "priority": "critical", "available": True, "attributes": {"booking_cost_inr": 150000}},
            {"id": "audience_seating", "name": "Audience Seating", "category": "audience", "type": "arrangement", "priority": "critical", "available": True, "attributes": {"capacity": 5000, "booking_cost_inr": 45000}},
            {"id": "live_performance", "name": "Live Performance", "category": "entertainment", "type": "activity", "priority": "critical", "available": True, "attributes": {"expected_demand": 5000}},
            {"id": "event_schedule", "name": "Event Schedule", "category": "entertainment", "type": "activity", "priority": "critical", "available": True, "attributes": {"duration_minutes": 240}},
            {"id": "food_vendor", "name": "Food Counters", "category": "food", "type": "vendor", "priority": "high", "available": True, "attributes": {"quantity": 10, "capacity": 5000, "booking_cost_inr": 60000}},
            {"id": "merchandise_supplier", "name": "Merchandise Supplier", "category": "merchandise", "type": "vendor", "priority": "medium", "available": True, "attributes": {"stock": 1800, "unit_cost_inr": 110}},
            {"id": "merchandise_booth", "name": "Merchandise Booth", "category": "merchandise", "type": "arrangement", "priority": "medium", "available": True, "attributes": {"quantity": 3, "stock": 1800, "expected_demand": 1600, "unit_cost_inr": 150}},
            {"id": "heated_shelter", "name": "Heated Shelter", "category": "winter_prep", "type": "resource", "priority": "high", "available": True, "attributes": {"quantity": 8, "capacity": 1200, "booking_cost_inr": 32000}},
        ],
        "resources": [
            {"id": "res_indoor_hall", "name": "Indoor Auditorium Hall B", "type": "venue", "primary_resource_id": "outdoor_venue", "available_quantity": 1, "backup_capacity": 3000, "activation_cost_inr": 60000, "activation_time_minutes": 90, "availability_status": "standby"},
            {"id": "res_split_session_ops", "name": "Two-Session Crowd Rotation Crew", "type": "operations", "primary_resource_id": "outdoor_venue", "available_quantity": 1, "backup_capacity": 5000, "activation_cost_inr": 80000, "activation_time_minutes": 30, "availability_status": "confirmed"},
            {"id": "res_diesel_gen", "name": "Dual 200kVA Silent Diesel Generators", "type": "power", "primary_resource_id": "power_supply", "available_quantity": 2, "backup_capacity": 400, "activation_cost_inr": 45000, "activation_time_minutes": 15, "availability_status": "standby"},
        ],
        "dependencies": [],
    }
]


def _read_json_if_exists(path: Path) -> Any:
    if path.exists() and path.is_file():
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    return None


class TemplateLoader:
    """Loads Member 4 JSON templates with read-only fallback to frontend mock fixtures."""

    def __init__(self, data_dir: str | None = None, frontend_mocks_dir: str | None = None) -> None:
        settings = get_settings()
        self.data_dir = Path(data_dir or settings.data_dir)
        self.frontend_mocks_dir = Path(frontend_mocks_dir or settings.frontend_mocks_dir)

    def load_templates(self) -> list[dict[str, Any]]:
        for candidate in (
            self.data_dir / "templates.json",
            self.data_dir / "templates" / "templates.json",
            self.frontend_mocks_dir / "templates.json",
        ):
            payload = _read_json_if_exists(candidate)
            if isinstance(payload, list) and payload:
                return copy.deepcopy(payload)
        return []

    def load_scenarios(self, occasion: str | None = None) -> list[dict[str, Any]]:
        candidates = []
        if occasion:
            candidates.append(self.data_dir / "scenarios" / f"{occasion}.json")
        candidates.extend(
            [
                self.data_dir / "scenarios.json",
                self.frontend_mocks_dir / "scenarios.json",
            ]
        )
        for candidate in candidates:
            payload = _read_json_if_exists(candidate)
            if isinstance(payload, list) and payload:
                return copy.deepcopy(payload)
        return copy.deepcopy(DEFAULT_SCENARIOS)

    def load_sample_events(self) -> list[dict[str, Any]]:
        for candidate in (
            self.data_dir / "events.json",
            self.data_dir / "sample_events.json",
            self.frontend_mocks_dir / "events.json",
        ):
            payload = _read_json_if_exists(candidate)
            if isinstance(payload, list) and payload:
                return copy.deepcopy(payload)
        return copy.deepcopy(DEFAULT_SAMPLE_EVENTS)

    def load_sample_graph(self, event_id: str = "evt_001") -> dict[str, Any] | None:
        if event_id != "evt_001":
            return None
        for candidate in (
            self.data_dir / "graph.json",
            self.frontend_mocks_dir / "graph.json",
        ):
            payload = _read_json_if_exists(candidate)
            if isinstance(payload, dict) and payload.get("event_id") == event_id:
                return copy.deepcopy(payload)
        return None
