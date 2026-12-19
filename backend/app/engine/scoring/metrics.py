"""Normalized 0-100 impact metric calculators (with attendee deduplication)."""

from __future__ import annotations

from typing import Any

from app.core.constants import PRIORITY_WEIGHTS
from app.utils.enums import NodeStatus

DISRUPTED_STATUSES = {
    NodeStatus.FAILED.value,
    NodeStatus.BLOCKED.value,
    NodeStatus.DEGRADED.value,
}


def calculate_critical_disruption(state: Any) -> float:
    """Weighted share of arrangements that are failed, blocked, or degraded."""
    nodes = list(state.nodes.values())
    if not nodes:
        return 0.0

    total_weight = sum(PRIORITY_WEIGHTS.get(n.priority, 0.45) for n in nodes)
    if total_weight <= 0:
        return 0.0

    disrupted_weight = 0.0
    for node in nodes:
        weight = PRIORITY_WEIGHTS.get(node.priority, 0.45)
        if node.status in (NodeStatus.FAILED.value, NodeStatus.BLOCKED.value):
            disrupted_weight += weight * 1.0
        elif node.status == NodeStatus.DEGRADED.value:
            disrupted_weight += weight * 0.55
        elif node.status == NodeStatus.WARNING.value:
            disrupted_weight += weight * 0.25
        elif node.status == NodeStatus.RECOVERING.value:
            disrupted_weight += weight * 0.20

    return round(min(100.0, (disrupted_weight / total_weight) * 100.0), 2)


def calculate_affected_attendees(state: Any) -> tuple[float, int]:
    """Deduplicated affected attendee percentage and headcount.

    Uses the maximum disrupted attendee exposure across nodes (capped at expected_attendees)
    rather than summing across nodes, preventing double-counting the same attendees.
    """
    expected = max(1, int(state.expected_attendees or 1))
    max_ratio = 0.0

    for node in state.nodes.values():
        if node.status not in DISRUPTED_STATUSES:
            continue
        attrs = node.attributes or {}
        demand = float(
            node.required_capacity
            or attrs.get("expected_demand")
            or attrs.get("capacity")
            or 0.0
        )
        # Attendance exposure factor based on node status and priority
        status_factor = (
            1.0
            if node.status in (NodeStatus.FAILED.value, NodeStatus.BLOCKED.value)
            else 0.5
        )
        if node.available_capacity < node.required_capacity and node.required_capacity > 0:
            shortage_ratio = (node.required_capacity - node.available_capacity) / node.required_capacity
            status_factor = max(status_factor * 0.6, min(1.0, shortage_ratio))

        if node.priority == "critical":
            node_share = 1.0 if demand <= 0 else min(1.0, demand / expected)
        elif node.priority == "high":
            node_share = 0.65 if demand <= 0 else min(0.85, demand / expected)
        else:
            node_share = 0.35 if demand <= 0 else min(0.5, demand / expected)

        exposure = node_share * status_factor
        if exposure > max_ratio:
            max_ratio = exposure

    count = int(round(min(expected, max_ratio * expected)))
    pct = round(min(100.0, (count / expected) * 100.0), 2)
    return pct, count


def calculate_schedule_delay(state: Any) -> tuple[float, int]:
    """Compute normalized delay metric and maximum delay in minutes."""
    max_delay = max((int(round(n.delay_minutes)) for n in state.nodes.values()), default=0)
    # Normalize against available event prep window (at least 60 min denominator)
    denom = max(60.0, float(state.time_until_event_minutes or 120.0))
    pct = round(min(100.0, (max_delay / denom) * 100.0), 2)
    return pct, max_delay


def calculate_resource_shortage(state: Any) -> float:
    """Compute normalized percentage shortage across capacity/stock/power/staff."""
    shortage_ratios: list[float] = []
    for shortage in state.resource_shortages:
        req = float(shortage.get("required", 0.0) or 0.0)
        avail = float(shortage.get("available", 0.0) or 0.0)
        if req > 0:
            shortage_ratios.append(min(1.0, max(0.0, (req - avail) / req)))

    for node in state.nodes.values():
        if node.required_capacity > 0 and node.available_capacity < node.required_capacity:
            shortage_ratios.append(
                min(1.0, (node.required_capacity - node.available_capacity) / node.required_capacity)
            )
        elif node.status == NodeStatus.FAILED.value and not node.backup_active:
            shortage_ratios.append(1.0)

    if not shortage_ratios:
        return 0.0
    avg_ratio = sum(shortage_ratios) / len(shortage_ratios)
    return round(min(100.0, avg_ratio * 100.0), 2)


def calculate_budget_overrun(state: Any, recovery_cost_inr: float = 0.0) -> float:
    """Compute normalized overrun against emergency budget reserve."""
    budget = float(state.emergency_budget_inr or 0.0)
    if budget <= 0:
        return 100.0 if recovery_cost_inr > 0 else 0.0
    if recovery_cost_inr <= budget:
        # Moderate utilization signal when spending emergency reserve
        return round((recovery_cost_inr / budget) * 20.0, 2)
    overrun = recovery_cost_inr - budget
    return round(min(100.0, 20.0 + (overrun / budget) * 80.0), 2)
