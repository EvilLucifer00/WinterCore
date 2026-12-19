"""Inject failure scenarios into a SimulationState."""

from __future__ import annotations

from typing import Any, Optional

from app.engine.simulation.event_logger import SimulationEventLogger
from app.engine.simulation.state import SimulationState
from app.utils.enums import NodeStatus


def _normalize_severity(raw_severity: Any) -> float:
    """Normalize severity whether supplied on [0, 1] scale or [0, 100] scale."""
    try:
        val = float(raw_severity)
    except (TypeError, ValueError):
        return 90.0
    if 0.0 <= val <= 1.0:
        return round(val * 100.0, 2)
    return round(min(100.0, max(0.0, val)), 2)


def _auto_apply_active_backup(state: SimulationState, node_id: str) -> bool:
    """Check if an already-active backup resource covers this failed node."""
    active_backups = state.find_active_backups_for(node_id)
    if not active_backups:
        return False
    node = state.get_node(node_id)
    if node is None:
        return False
    total_backup_cap = sum(b.capacity for b in active_backups)
    required = node.required_capacity or float(node.attributes.get("capacity", 0) or 0)
    if required <= 0 or total_backup_cap >= required:
        node.backup_active = True
        node.active_backup_ids = [b.resource_id for b in active_backups]
        node.available_capacity = max(node.available_capacity, total_backup_cap)
        node.mark_status(
            NodeStatus.RECOVERING,
            f"Covered by pre-activated backup: {', '.join(b.name for b in active_backups)}",
        )
        return True
    # Partial backup coverage reduces impact to degraded
    node.available_capacity = max(node.available_capacity, total_backup_cap)
    node.active_backup_ids = [b.resource_id for b in active_backups]
    return False


def disable_node(
    state: SimulationState,
    node_id: str,
    reason: str = "Disabled by failure scenario",
) -> bool:
    """Mark a node unavailable unless fully covered by an already-active backup."""
    node = state.get_node(node_id)
    if node is None:
        return False
    node.available = False
    if _auto_apply_active_backup(state, node_id):
        return True
    if node.type == "power" or "power" in node.node_id:
        node.available_resources["power_kva"] = 0.0
        state.available_power_kva = max(0.0, state.available_power_kva - node.available_capacity)
    node.available_capacity = 0.0
    node.mark_status(NodeStatus.FAILED, reason)
    return True


def reduce_capacity(
    state: SimulationState,
    node_id: str,
    percentage: float,
    reason: Optional[str] = None,
) -> bool:
    """Reduce a node's available capacity or stock by a percentage (0-100)."""
    node = state.get_node(node_id)
    if node is None:
        return False
    pct = min(100.0, max(0.0, float(percentage)))
    factor = max(0.0, 1.0 - (pct / 100.0))

    if node.available_capacity > 0:
        original = node.available_capacity
        node.available_capacity = round(original * factor, 2)
    if "stock" in node.available_resources:
        original_stock = node.available_resources["stock"]
        node.available_resources["stock"] = round(original_stock * factor, 2)
        state.add_shortage(
            f"{node.label} Stock",
            required=node.allocated_resources.get("expected_demand", original_stock),
            available=node.available_resources["stock"],
            unit="units",
        )
    if "power_kva" in node.available_resources:
        original_power = node.available_resources["power_kva"]
        node.available_resources["power_kva"] = round(original_power * factor, 2)
        state.available_power_kva = max(
            0.0, state.available_power_kva - (original_power - node.available_resources["power_kva"])
        )

    if pct >= 85 and not _auto_apply_active_backup(state, node_id):
        node.available = False
        node.mark_status(
            NodeStatus.FAILED,
            reason or f"Capacity reduced by {pct:.0f}%",
        )
    elif pct > 0:
        node.mark_status(
            NodeStatus.DEGRADED,
            reason or f"Capacity reduced by {pct:.0f}%",
        )
    return True


def delay_resource(
    state: SimulationState,
    node_id: str,
    minutes: float,
    reason: Optional[str] = None,
) -> bool:
    """Inject a schedule delay onto a node/resource."""
    node = state.get_node(node_id)
    if node is None:
        return False
    delay = max(0.0, float(minutes))
    node.delay_minutes += delay
    window = float(state.time_until_event_minutes or 120.0)
    status = NodeStatus.FAILED if node.delay_minutes > window else NodeStatus.DEGRADED
    node.mark_status(status, reason or f"Delayed by {delay:.0f} minutes")
    return True


def increase_demand(
    state: SimulationState,
    node_id: str,
    percentage: float,
    reason: Optional[str] = None,
) -> bool:
    """Increase expected demand on a node (and attendance if crowd-facing)."""
    node = state.get_node(node_id)
    if node is None:
        return False
    pct = max(0.0, float(percentage))
    multiplier = 1.0 + pct / 100.0

    base_req = node.required_capacity or float(state.expected_attendees)
    new_req = round(base_req * multiplier, 2)
    node.required_capacity = new_req
    if "expected_demand" in node.allocated_resources:
        node.allocated_resources["expected_demand"] = round(
            node.allocated_resources["expected_demand"] * multiplier, 2
        )

    if node.available_capacity > 0 and new_req > node.available_capacity:
        state.add_shortage(
            f"{node.label} Capacity",
            required=new_req,
            available=node.available_capacity,
            unit="attendees",
        )
        node.mark_status(
            NodeStatus.DEGRADED,
            reason or f"Demand surged by +{pct:.0f}% ({new_req:.0f} vs {node.available_capacity:.0f} cap)",
        )
    else:
        node.mark_status(
            NodeStatus.WARNING,
            reason or f"Demand increased by +{pct:.0f}%",
        )
    return True


def _pick_default_target(state: SimulationState, scenario_type: str) -> Optional[str]:
    if not state.nodes:
        return None
    preferred_types = {
        "venue_unavailable": ("venue",),
        "winter_rainfall": ("venue",),
        "power_failure": ("power",),
        "vendor_cancellation": ("vendor", "food"),
        "merchandise_shortage": ("merchandise",),
        "cold_wave": ("winter_prep", "power"),
        "visitor_surge": ("audience", "venue"),
        "dense_fog": ("transportation", "vendor"),
        "transportation_delay": ("transportation", "vendor"),
        "volunteer_shortage": ("staffing", "audience"),
    }
    wanted = preferred_types.get(scenario_type, ())
    for nid, node in state.nodes.items():
        if node.type in wanted:
            return nid
    return next(iter(state.nodes.keys()))


def inject_failure(
    state: SimulationState,
    scenario: dict[str, Any],
    logger: Optional[SimulationEventLogger] = None,
) -> tuple[str, float]:
    """Apply a structured failure scenario to SimulationState.

    Returns (target_node_id, normalized_severity_0_100).
    """
    scenario_type = str(scenario.get("type", "venue_unavailable")).lower()
    severity = _normalize_severity(scenario.get("severity", 90))
    target_id = scenario.get("target_node") or _pick_default_target(state, scenario_type)
    if not target_id or target_id not in state.nodes:
        target_id = _pick_default_target(state, scenario_type)
    if not target_id:
        raise ValueError("Cannot inject failure into an empty event graph.")

    params = scenario.get("parameters", {}) or {}
    cause = str(scenario.get("cause") or "")
    node = state.nodes[target_id]
    prev_status = node.status

    label = str(
        scenario.get("label")
        or scenario_type.replace("_", " ").title()
    )
    state.root_cause = target_id
    state.scenario = {
        "type": scenario_type,
        "label": label,
        "target_node": target_id,
        "severity": severity,
        "cause": cause or f"Simulated {scenario_type.replace('_', ' ')} affecting {node.label}.",
    }

    if scenario_type == "venue_unavailable":
        if severity >= 60:
            disable_node(state, target_id, f"{node.label} became unavailable ({cause or 'advisory'})")
            if node.required_capacity > 0 and not node.backup_active:
                best_backup = max(
                    (b.capacity for b in state.find_available_backups_for(target_id)),
                    default=0.0,
                )
                state.add_shortage(
                    "Covered Crowd Capacity",
                    required=node.required_capacity,
                    available=best_backup,
                    unit="attendees",
                )
        else:
            reduce_capacity(state, target_id, severity, f"Partial venue closure ({severity:.0f}%)")
        node.delay_minutes = max(node.delay_minutes, round(severity * 1.25))

    elif scenario_type == "vendor_cancellation":
        if severity >= 55:
            disable_node(state, target_id, f"Vendor cancelled: {node.label}")
        else:
            reduce_capacity(state, target_id, severity, f"Vendor fulfillment dropped {severity:.0f}%")
        node.delay_minutes = max(node.delay_minutes, round(severity * 1.1))

    elif scenario_type == "power_failure":
        pct_lost = float(params.get("percentage_lost", severity))
        if pct_lost >= 90:
            disable_node(state, target_id, f"Main power supply lost ({pct_lost:.0f}%)")
        else:
            reduce_capacity(state, target_id, pct_lost, f"Power supply reduced by {pct_lost:.0f}%")
        node.delay_minutes = max(node.delay_minutes, round(severity * 0.9))

    elif scenario_type == "merchandise_shortage":
        shortage_qty = params.get("shortage_quantity")
        if shortage_qty is not None and "stock" in node.available_resources:
            orig_stock = node.available_resources["stock"]
            new_stock = max(0.0, orig_stock - float(shortage_qty))
            node.available_resources["stock"] = new_stock
            demand = node.allocated_resources.get("expected_demand", orig_stock)
            state.add_shortage(f"{node.label} Stock", required=demand, available=new_stock, unit="units")
            node.mark_status(
                NodeStatus.FAILED if new_stock <= 0 else NodeStatus.DEGRADED,
                f"Stock reduced by {float(shortage_qty):.0f} units",
            )
        else:
            reduce_capacity(state, target_id, severity, f"Inventory dropped by {severity:.0f}%")

    elif scenario_type in ("dense_fog", "transportation_delay"):
        delay_min = float(params.get("delay_duration_minutes", max(30, round(severity * 1.1))))
        delay_resource(state, target_id, delay_min, f"{label}: +{delay_min:.0f} min delay")

    elif scenario_type == "winter_rainfall":
        reduce_capacity(state, target_id, severity, f"Winter rainfall impacted {node.label}")
        node.delay_minutes = max(node.delay_minutes, round(severity * 0.85))

    elif scenario_type == "cold_wave":
        increase_demand(state, target_id, max(20.0, severity * 0.8), f"Cold wave surged demand on {node.label}")
        node.delay_minutes = max(node.delay_minutes, round(severity * 0.25))

    elif scenario_type == "visitor_surge":
        add_pct = float(params.get("additional_attendance_pct", max(15.0, severity * 0.5)))
        increase_demand(state, target_id, add_pct, f"Visitor surge (+{add_pct:.0f}% attendance)")
        node.delay_minutes = max(node.delay_minutes, round(add_pct * 1.2))

    elif scenario_type == "volunteer_shortage":
        unavail = float(params.get("unavailable_count", max(1, round(state.available_staff * severity / 100))))
        before_staff = state.available_staff
        state.available_staff = max(0.0, state.available_staff - unavail)
        node.available_resources["staff"] = state.available_staff
        state.add_shortage("Event Volunteers", required=before_staff or unavail, available=state.available_staff, unit="volunteers")
        node.mark_status(
            NodeStatus.FAILED if state.available_staff <= 0 else NodeStatus.DEGRADED,
            f"{unavail:.0f} volunteers unavailable",
        )
        node.delay_minutes = max(node.delay_minutes, round(severity * 0.6))

    else:
        if severity >= 70:
            disable_node(state, target_id, cause or f"{node.label} disrupted")
        else:
            reduce_capacity(state, target_id, severity, cause or f"{node.label} degraded")

    if logger:
        logger.log(
            phase="root",
            node_id=target_id,
            status=node.status,
            edge_ids=[],
            event_type="FAILURE_INJECTED",
            cause=state.scenario["cause"],
            previous_status=prev_status,
            current_status=node.status,
            message=(
                f"{node.label} experienced {scenario_type.replace('_', ' ')} "
                f"(severity {severity:.0f}%)"
            ),
        )

    return target_id, severity
