"""Evaluate whether a node's incoming dependencies are satisfied."""

from __future__ import annotations

from typing import Any

from app.engine.graph.graph_builder import MultiDiGraph
from app.utils.enums import (
    DEPENDENCY_TYPE_TO_CONDITION,
    DependencyCondition,
    NodeStatus,
)

NON_OPERATIONAL_STATUSES = {NodeStatus.FAILED.value, NodeStatus.BLOCKED.value}


def _resolve_condition(edge_data: dict[str, Any]) -> DependencyCondition:
    explicit = edge_data.get("condition")
    if explicit and explicit in DEPENDENCY_TYPE_TO_CONDITION:
        return DEPENDENCY_TYPE_TO_CONDITION[explicit]
    dep_type = edge_data.get("type", "all_required")
    if not edge_data.get("required", True) and dep_type == "all_required":
        return DependencyCondition.OPTIONAL
    return DEPENDENCY_TYPE_TO_CONDITION.get(dep_type, DependencyCondition.ALL)


def _node_is_backup_covered(node_id: str, state: Any) -> bool:
    """Return True if an active backup resource covers 100% of this node's failure."""
    node_state = state.get_node(node_id)
    if node_state is None:
        return False
    return bool(getattr(node_state, "backup_active", False))


def evaluate_node_dependencies(
    graph: MultiDiGraph,
    node_id: str,
    state: Any,
) -> tuple[NodeStatus, list[str], list[str]]:
    """Evaluate incoming edges for node_id against current simulation state.

    Returns:
        (resulting_status, failure_reasons, triggering_edge_ids)
    """
    incoming = list(graph.in_edges(node_id, keys=True, data=True))
    if not incoming:
        return NodeStatus.HEALTHY, [], []

    any_group: list[tuple[str, str, dict[str, Any]]] = []
    all_group: list[tuple[str, str, dict[str, Any]]] = []
    capacity_group: list[tuple[str, str, dict[str, Any]]] = []
    optional_group: list[tuple[str, str, dict[str, Any]]] = []
    time_group: list[tuple[str, str, dict[str, Any]]] = []

    for src, _, key, data in incoming:
        cond = _resolve_condition(data)
        edge_id = data.get("id", str(key))
        if cond == DependencyCondition.ANY:
            any_group.append((src, edge_id, data))
        elif cond == DependencyCondition.CAPACITY:
            capacity_group.append((src, edge_id, data))
        elif cond == DependencyCondition.OPTIONAL:
            optional_group.append((src, edge_id, data))
        elif cond == DependencyCondition.TIME:
            time_group.append((src, edge_id, data))
        else:
            all_group.append((src, edge_id, data))

    reasons: list[str] = []
    triggered_edges: list[str] = []
    hard_blocked = False
    degraded = False

    # ALL: every required prerequisite must be operational (or covered by active backup)
    for src, edge_id, data in all_group:
        src_state = state.get_node(src)
        if src_state is None:
            continue
        if not data.get("required", True):
            if src_state.status in NON_OPERATIONAL_STATUSES or src_state.status == NodeStatus.DEGRADED.value:
                degraded = True
                reasons.append(f"Optional dependency '{src}' is {src_state.status}")
                triggered_edges.append(edge_id)
            continue

        if src_state.status in NON_OPERATIONAL_STATUSES and not _node_is_backup_covered(src, state):
            hard_blocked = True
            reasons.append(f"Required dependency '{src}' is {src_state.status}")
            triggered_edges.append(edge_id)
        elif src_state.status == NodeStatus.DEGRADED.value:
            degraded = True
            reasons.append(f"Required dependency '{src}' is degraded")
            triggered_edges.append(edge_id)

    # ANY: at least one alternative prerequisite must be operational
    if any_group:
        healthy_alts = []
        for src, edge_id, _ in any_group:
            src_state = state.get_node(src)
            if src_state and (
                src_state.status not in NON_OPERATIONAL_STATUSES
                or _node_is_backup_covered(src, state)
            ):
                healthy_alts.append(src)
        if not healthy_alts:
            # If ANY edges are optional, degrade; if required, block
            any_required = any(data.get("required", True) for _, _, data in any_group)
            if any_required:
                hard_blocked = True
            else:
                degraded = True
            reasons.append("No alternative dependency is currently available")
            triggered_edges.extend(eid for _, eid, _ in any_group)
        else:
            # At least one alternative works — check if a primary failed to annotate softly
            for src, edge_id, _ in any_group:
                src_state = state.get_node(src)
                if src_state and src_state.status in NON_OPERATIONAL_STATUSES:
                    if not all(data.get("required", True) for _, _, data in any_group):
                        degraded = True
                        reasons.append(f"Alternative '{src}' unavailable; operating on backup path")
                        triggered_edges.append(edge_id)

    # CAPACITY: prerequisite must provide at least min_capacity (or not be failed)
    for src, edge_id, data in capacity_group:
        src_state = state.get_node(src)
        if src_state is None:
            continue
        min_cap = data.get("min_capacity")
        if min_cap is not None:
            if src_state.available_capacity < float(min_cap):
                if data.get("required", True):
                    hard_blocked = True
                else:
                    degraded = True
                reasons.append(
                    f"Dependency '{src}' capacity {src_state.available_capacity:.0f} "
                    f"below required {float(min_cap):.0f}"
                )
                triggered_edges.append(edge_id)
        elif src_state.status in NON_OPERATIONAL_STATUSES and not _node_is_backup_covered(src, state):
            if data.get("required", True):
                degraded = True  # minimum_capacity with degraded primary venue reduces throughput
            reasons.append(f"Capacity dependency '{src}' is {src_state.status}")
            triggered_edges.append(edge_id)
        elif src_state.status == NodeStatus.DEGRADED.value:
            degraded = True
            reasons.append(f"Capacity dependency '{src}' is degraded")
            triggered_edges.append(edge_id)

    # TIME: prerequisite delay must not exceed deadline
    for src, edge_id, data in time_group:
        src_state = state.get_node(src)
        if src_state is None:
            continue
        deadline = data.get("deadline_minutes")
        if src_state.status in NON_OPERATIONAL_STATUSES:
            hard_blocked = True
            reasons.append(f"Time-critical dependency '{src}' is {src_state.status}")
            triggered_edges.append(edge_id)
        elif deadline is not None and src_state.delay_minutes > float(deadline):
            degraded = True
            reasons.append(
                f"Dependency '{src}' delayed by {src_state.delay_minutes:.0f} min "
                f"(deadline {float(deadline):.0f} min)"
            )
            triggered_edges.append(edge_id)

    # OPTIONAL: failure degrades service quality without hard blocking
    for src, edge_id, _ in optional_group:
        src_state = state.get_node(src)
        if src_state and src_state.status in (
            NON_OPERATIONAL_STATUSES | {NodeStatus.DEGRADED.value}
        ):
            degraded = True
            reasons.append(f"Optional dependency '{src}' is {src_state.status}")
            triggered_edges.append(edge_id)

    if hard_blocked:
        return NodeStatus.BLOCKED, reasons, triggered_edges
    if degraded:
        return NodeStatus.DEGRADED, reasons, triggered_edges
    return NodeStatus.HEALTHY, [], []
