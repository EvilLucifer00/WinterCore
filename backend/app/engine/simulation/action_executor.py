"""Apply recovery actions to an independent cloned SimulationState."""

from __future__ import annotations

from typing import Any

from app.engine.graph.dependency_resolver import evaluate_node_dependencies
from app.engine.graph.graph_builder import MultiDiGraph
from app.engine.simulation.state import SimulationState
from app.utils.enums import ACTION_TYPE_ALIASES, NodeStatus, RecoveryActionType


def _normalize_action(action: Any) -> dict[str, Any]:
    if hasattr(action, "model_dump"):
        return action.model_dump()
    if isinstance(action, dict):
        return dict(action)
    return {
        "type": getattr(action, "type", ""),
        "target": getattr(action, "target", ""),
        "resource_id": getattr(action, "resource_id", None),
        "allocated_attendees": getattr(action, "allocated_attendees", None),
        "allocated_quantity": getattr(action, "allocated_quantity", None),
        "sessions": getattr(action, "sessions", None),
        "delay_minutes": getattr(action, "delay_minutes", None),
        "cost_override_inr": getattr(action, "cost_override_inr", None),
        "parameters": getattr(action, "parameters", {}) or {},
    }


def _recompute_downstream(
    graph: MultiDiGraph,
    state: SimulationState,
    origin_node_id: str,
) -> list[str]:
    """Re-evaluate downstream nodes after recovering an upstream prerequisite."""
    recovered: list[str] = []
    frontier = [origin_node_id]
    visited = {origin_node_id}

    while frontier:
        current = frontier.pop(0)
        for _, target in graph.out_edges(current):
            if target in visited:
                continue
            visited.add(target)
            node = state.get_node(target)
            if node is None:
                continue
            new_status, reasons, _ = evaluate_node_dependencies(graph, target, state)
            if new_status == NodeStatus.HEALTHY and node.status in (
                NodeStatus.BLOCKED.value,
                NodeStatus.DEGRADED.value,
            ):
                node.available = True
                node.status = NodeStatus.HEALTHY.value
                node.failure_reasons.clear()
                node.delay_minutes = max(0.0, node.delay_minutes * 0.25)
                recovered.append(target)
            elif new_status == NodeStatus.DEGRADED and node.status == NodeStatus.BLOCKED.value:
                node.available = True
                node.status = NodeStatus.DEGRADED.value
                node.delay_minutes = max(0.0, node.delay_minutes * 0.5)
                if reasons:
                    node.failure_reasons = reasons
                recovered.append(target)
            frontier.append(target)
    return recovered


def apply_recovery_actions(
    graph: MultiDiGraph,
    state: SimulationState,
    actions: list[Any],
) -> dict[str, Any]:
    """Execute recovery actions on a cloned state (caller should restore from snapshot first)."""
    activated_nodes: list[str] = []
    total_cost = 0.0
    max_activation_time = 0.0
    charged_resources: set[str] = set()

    for raw_action in actions:
        action = _normalize_action(raw_action)
        action_type_str = str(action.get("type", ""))
        canonical = ACTION_TYPE_ALIASES.get(action_type_str)
        target_id = str(action.get("target", ""))
        resource_id = action.get("resource_id")

        node = state.get_node(target_id)
        resource = state.get_resource(resource_id) if resource_id else None

        cost = 0.0
        if action.get("cost_override_inr") is not None:
            cost = float(action["cost_override_inr"])
        elif resource and resource.resource_id not in charged_resources:
            cost = float(resource.activation_cost_inr)
            charged_resources.add(resource.resource_id)
            max_activation_time = max(max_activation_time, float(resource.activation_time_minutes))
            resource.activated = True

        total_cost += cost
        state.spent_emergency_budget_inr += cost

        if resource:
            alloc = float(
                action.get("allocated_attendees")
                or action.get("allocated_quantity")
                or 0.0
            )
            if alloc > 0:
                resource.allocated_capacity += alloc
            resource.allocated_quantity = min(resource.available_quantity, resource.allocated_quantity + 1)

        if node:
            if canonical in (
                RecoveryActionType.ACTIVATE_BACKUP,
                RecoveryActionType.CHANGE_VENUE,
                RecoveryActionType.SWITCH_VENDOR,
            ):
                node.available = True
                req_cap = float(node.required_capacity or 0.0)
                sessions = int(action.get("sessions") or 1)
                effective_req = req_cap / max(1, sessions)
                backup_cap = float(resource.capacity) if resource else 0.0

                if resource:
                    if resource.resource_id not in node.active_backup_ids:
                        node.active_backup_ids.append(resource.resource_id)
                    node.available_capacity = max(node.available_capacity, backup_cap)
                    if node.type == "power" or "power" in node.node_id:
                        node.available_resources["power_kva"] = max(
                            node.available_resources.get("power_kva", 0.0),
                            backup_cap,
                        )
                        state.available_power_kva += backup_cap
                node.delay_minutes = max(
                    0.0,
                    float(resource.activation_time_minutes if resource else node.delay_minutes * 0.25),
                )
                if backup_cap > 0 and effective_req > 0 and backup_cap < effective_req:
                    node.backup_active = False
                    node.status = NodeStatus.DEGRADED.value
                    shortage = effective_req - backup_cap
                    node.failure_reasons = [
                        f"Backup covers {backup_cap:,.0f} of {effective_req:,.0f} (short by {shortage:,.0f})"
                    ]
                else:
                    node.backup_active = True
                    node.status = NodeStatus.RECOVERING.value
                activated_nodes.append(target_id)

            elif canonical == RecoveryActionType.REALLOCATE_RESOURCE:
                node.available = True
                if resource and resource.capacity > 0:
                    node.available_capacity = max(node.available_capacity, resource.capacity)
                node.delay_minutes = max(0.0, node.delay_minutes * 0.35)
                node.status = NodeStatus.HEALTHY.value
                activated_nodes.append(target_id)

            elif canonical == RecoveryActionType.RESCHEDULE_ACTIVITY:
                sessions = int(action.get("sessions") or 2)
                if sessions > 1 and node.required_capacity > 0:
                    node.required_capacity = round(node.required_capacity / sessions, 2)
                node.available = True
                node.delay_minutes = float(action.get("delay_minutes") or 30.0)
                node.status = NodeStatus.WARNING.value
                activated_nodes.append(target_id)

            elif canonical == RecoveryActionType.TRANSFER_INVENTORY:
                qty = float(action.get("allocated_quantity") or (resource.capacity if resource else 0.0))
                node.available_resources["stock"] = node.available_resources.get("stock", 0.0) + qty
                demand = node.allocated_resources.get("expected_demand", node.required_capacity)
                node.status = (
                    NodeStatus.HEALTHY.value
                    if node.available_resources["stock"] >= demand
                    else NodeStatus.DEGRADED.value
                )
                activated_nodes.append(target_id)

            elif canonical == RecoveryActionType.REDUCE_DEMAND:
                reduction = float(action.get("allocated_attendees") or 0.0)
                if reduction > 0:
                    node.required_capacity = max(0.0, node.required_capacity - reduction)
                if node.available_capacity >= node.required_capacity:
                    node.status = NodeStatus.HEALTHY.value
                activated_nodes.append(target_id)

            recovered_downstream = _recompute_downstream(graph, state, target_id)
            activated_nodes.extend(recovered_downstream)

        state.applied_actions.append(action)

    # Refresh remaining shortages after recovery
    new_shortages = []
    for node in state.nodes.values():
        if node.required_capacity > 0 and node.available_capacity < node.required_capacity and not node.backup_active:
            new_shortages.append(
                {
                    "resource": f"{node.label} Capacity",
                    "required": node.required_capacity,
                    "available": node.available_capacity,
                    "unit": str(node.attributes.get("unit", "attendees")),
                }
            )
    state.resource_shortages = new_shortages

    deduped_nodes: list[str] = []
    for nid in activated_nodes:
        if nid not in deduped_nodes:
            deduped_nodes.append(nid)

    return {
        "activated_backup_nodes": deduped_nodes,
        "estimated_cost_inr": round(total_cost, 2),
        "activation_time_minutes": round(max_activation_time, 2),
        "node_statuses": state.get_node_statuses(),
    }
