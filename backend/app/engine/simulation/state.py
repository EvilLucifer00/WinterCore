"""In-memory operational state representation for deterministic event simulation."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Optional

from app.utils.enums import NodeStatus


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


@dataclass
class NodeState:
    node_id: str
    label: str
    type: str = "arrangement"
    priority: str = "medium"
    status: str = NodeStatus.HEALTHY.value
    available: bool = True
    available_capacity: float = 0.0
    required_capacity: float = 0.0
    available_resources: dict[str, float] = field(default_factory=dict)
    allocated_resources: dict[str, float] = field(default_factory=dict)
    failure_reasons: list[str] = field(default_factory=list)
    delay_minutes: float = 0.0
    backup_active: bool = False
    active_backup_ids: list[str] = field(default_factory=list)
    attributes: dict[str, Any] = field(default_factory=dict)

    def mark_status(self, new_status: NodeStatus | str, reason: Optional[str] = None) -> None:
        value = new_status.value if isinstance(new_status, NodeStatus) else str(new_status)
        self.status = value
        if reason and reason not in self.failure_reasons:
            self.failure_reasons.append(reason)


@dataclass
class ResourceState:
    resource_id: str
    name: str
    type: str = "backup"
    backup_for: Optional[str] = None
    available_quantity: float = 1.0
    allocated_quantity: float = 0.0
    capacity: float = 0.0
    allocated_capacity: float = 0.0
    activation_cost_inr: float = 0.0
    activation_time_minutes: float = 30.0
    available: bool = True
    activated: bool = False
    availability_status: str = "standby"

    @property
    def remaining_capacity(self) -> float:
        return max(0.0, self.capacity - self.allocated_capacity)

    @property
    def remaining_quantity(self) -> float:
        return max(0.0, self.available_quantity - self.allocated_quantity)


@dataclass
class SimulationState:
    event_id: str
    event_name: str = "Configured Event"
    expected_attendees: int = 1000
    budget_inr: float = 1000000.0
    emergency_budget_inr: float = 100000.0
    spent_emergency_budget_inr: float = 0.0
    time_until_event_minutes: float = 120.0
    available_staff: float = 0.0
    available_power_kva: float = 0.0
    nodes: dict[str, NodeState] = field(default_factory=dict)
    resources: dict[str, ResourceState] = field(default_factory=dict)
    affected_edge_ids: list[str] = field(default_factory=list)
    resource_shortages: list[dict[str, Any]] = field(default_factory=list)
    applied_actions: list[dict[str, Any]] = field(default_factory=list)
    logs: list[dict[str, Any]] = field(default_factory=list)
    root_cause: Optional[str] = None
    scenario: dict[str, Any] = field(default_factory=dict)

    def get_node(self, node_id: str) -> Optional[NodeState]:
        return self.nodes.get(node_id)

    def get_resource(self, resource_id: str) -> Optional[ResourceState]:
        return self.resources.get(resource_id)

    def get_node_statuses(self) -> dict[str, str]:
        return {nid: node.status for nid, node in self.nodes.items()}

    def remaining_emergency_budget(self) -> float:
        return max(0.0, self.emergency_budget_inr - self.spent_emergency_budget_inr)

    def add_shortage(
        self,
        resource: str,
        required: float,
        available: float,
        unit: str = "units",
    ) -> None:
        self.resource_shortages.append(
            {
                "resource": resource,
                "required": round(float(required), 2),
                "available": round(float(available), 2),
                "unit": unit,
            }
        )

    def find_active_backups_for(self, node_id: str) -> list[ResourceState]:
        return [
            r
            for r in self.resources.values()
            if r.backup_for == node_id and r.available and r.activated
        ]

    def find_available_backups_for(self, node_id: str) -> list[ResourceState]:
        return [
            r
            for r in self.resources.values()
            if r.backup_for == node_id and r.available and r.availability_status != "unavailable"
        ]

    @classmethod
    def from_event_and_graph(cls, event_config: Any, graph: Any) -> "SimulationState":
        """Build a clean baseline SimulationState from event config and dependency graph."""
        event_id = _get(event_config, "id", graph.graph.get("event_id", "evt_unknown"))
        event_name = _get(event_config, "name", "Configured Event")
        expected_attendees = int(_get(event_config, "expected_attendees", 1000) or 1000)
        budget_inr = float(_get(event_config, "budget_inr", 1000000) or 0)
        emergency_budget_inr = float(_get(event_config, "emergency_budget_inr", 100000) or 0)
        time_until = float(_get(event_config, "time_until_event_minutes", 120) or 120)
        available_staff = float(_get(event_config, "available_volunteers", 0) or 0)

        state = cls(
            event_id=event_id,
            event_name=event_name,
            expected_attendees=expected_attendees,
            budget_inr=budget_inr,
            emergency_budget_inr=emergency_budget_inr,
            time_until_event_minutes=time_until,
            available_staff=available_staff,
        )

        # Populate node states from graph nodes
        total_power = 0.0
        for node_id, data in graph.nodes(data=True):
            attrs = copy.deepcopy(data.get("attributes", {}) or {})
            node_type = str(data.get("type", data.get("category", "arrangement")))
            available = bool(data.get("available", True))
            capacity = float(attrs.get("capacity", 0) or 0)
            req_cap = float(attrs.get("expected_demand", 0) or 0)
            if req_cap <= 0 and node_type in ("venue", "audience") and capacity > 0:
                req_cap = float(min(expected_attendees, capacity)) if capacity < expected_attendees else float(expected_attendees)
            elif req_cap <= 0 and node_type == "activity" and data.get("priority") == "critical":
                req_cap = float(expected_attendees)

            avail_res: dict[str, float] = {}
            alloc_res: dict[str, float] = {}
            if "stock" in attrs:
                avail_res["stock"] = float(attrs["stock"])
            if "expected_demand" in attrs:
                alloc_res["expected_demand"] = float(attrs["expected_demand"])
            if node_type == "power" or "power" in node_id:
                power_cap = capacity or float(attrs.get("power_kva", 0) or 0)
                avail_res["power_kva"] = power_cap
                total_power += power_cap
            if "staff_available" in attrs:
                avail_res["staff"] = float(attrs["staff_available"])
            if "staff_required" in attrs:
                alloc_res["staff"] = float(attrs["staff_required"])

            state.nodes[node_id] = NodeState(
                node_id=node_id,
                label=str(data.get("label", node_id)),
                type=node_type,
                priority=str(data.get("priority", "medium")),
                status=NodeStatus.HEALTHY.value if available else NodeStatus.INACTIVE.value,
                available=available,
                available_capacity=capacity if available else 0.0,
                required_capacity=req_cap,
                available_resources=avail_res,
                allocated_resources=alloc_res,
                attributes=attrs,
            )

        state.available_power_kva = total_power

        # Populate resources / backups
        for idx, res in enumerate(_get(event_config, "resources", []) or [], start=1):
            rid = str(_get(res, "id", f"res_{idx}"))
            r_name = str(_get(res, "name", rid))
            r_type = str(_get(res, "type", "backup"))
            backup_for = _get(res, "backup_for") or _get(res, "primary_resource_id")
            target = state.get_node(backup_for) if backup_for else None
            if r_type == "backup" and target and target.type == "venue":
                r_type = "venue"
            quantity = _get(res, "available_quantity", 1)
            avail_qty = float(1 if quantity is None else quantity)
            cap = _get(res, "backup_capacity")
            if cap is None:
                cap = _get(res, "capacity", 0)
            cost = float(_get(res, "activation_cost_inr", 0) or 0)
            act_time = float(_get(res, "activation_time_minutes", 30) or 0)
            status = str(_get(res, "availability_status", "standby"))
            is_avail = bool(_get(res, "available", True)) and status != "unavailable" and avail_qty > 0
            # Already-confirmed auto-active backups can be flagged explicitly via "active"
            already_active = bool(_get(res, "active", False)) or status == "active"

            state.resources[rid] = ResourceState(
                resource_id=rid,
                name=r_name,
                type=r_type,
                backup_for=backup_for,
                available_quantity=avail_qty,
                capacity=float(cap or 0),
                activation_cost_inr=cost,
                activation_time_minutes=act_time,
                available=is_avail,
                activated=already_active,
                availability_status=status,
            )

        return state
