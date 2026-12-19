"""Aggregate constraint validator returning structured feedback for the AI agent."""

from __future__ import annotations

from typing import Any, Optional

from app.engine.constraints.budget_constraint import check_budget_constraint
from app.engine.constraints.capacity_constraint import check_capacity_constraint
from app.engine.constraints.dependency_constraint import check_dependency_constraint
from app.engine.constraints.resource_constraint import check_resource_constraint
from app.engine.constraints.time_constraint import check_time_constraint
from app.engine.graph.graph_builder import MultiDiGraph
from app.engine.simulation.state import SimulationState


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


def validate_constraints_raw(
    available_budget: float | None = None,
    recovery_cost: float | None = None,
    required_capacity: float | None = None,
    available_capacity: float | None = None,
    required_time_minutes: float | None = None,
    available_time_minutes: float | None = None,
) -> dict[str, Any]:
    """Validate scalar constraint inputs directly (useful for unit tests & tool calls)."""
    violations: list[dict[str, Any]] = []
    if available_budget is not None and recovery_cost is not None:
        violations.extend(check_budget_constraint(available_budget, recovery_cost))
    if required_capacity is not None and available_capacity is not None:
        violations.extend(check_capacity_constraint(required_capacity, available_capacity))
    if required_time_minutes is not None and available_time_minutes is not None:
        violations.extend(check_time_constraint(required_time_minutes, available_time_minutes))
    return {
        "is_feasible": len(violations) == 0,
        "violations": violations,
        "estimated_cost_inr": round(float(recovery_cost or 0.0), 2),
        "activation_time_minutes": round(float(required_time_minutes or 0.0), 2),
        "warnings": [],
    }


def validate_recovery_plan(
    state: SimulationState,
    actions: list[Any],
    graph: Optional[MultiDiGraph] = None,
) -> dict[str, Any]:
    """Validate all budget, capacity, time, resource, and dependency constraints."""
    normalized = [_normalize_action(a) for a in actions]
    violations: list[dict[str, Any]] = []
    warnings: list[str] = []

    if not normalized:
        return {
            "is_feasible": False,
            "violations": [
                {
                    "type": "INVALID_ACTION",
                    "required": 1,
                    "available": 0,
                    "shortage": 1,
                    "unit": "action",
                    "message": "Recovery plan must contain at least one action.",
                }
            ],
            "estimated_cost_inr": 0.0,
            "activation_time_minutes": 0.0,
            "warnings": [],
        }

    # Check if plan includes a session-split action
    split_sessions = 1
    for action in normalized:
        action_type = str(action.get("type", "")).lower()
        if "split" in action_type or (action.get("sessions") and int(action["sessions"]) > 1):
            split_sessions = max(split_sessions, int(action.get("sessions") or 2))

    # Resource existence & double-allocation checks
    violations.extend(check_resource_constraint(state, normalized))

    # Aggregate cost, max activation time, and per-action capacity checks
    total_cost = 0.0
    max_activation_time = 0.0
    charged_resources: set[str] = set()

    for action in normalized:
        res_id = action.get("resource_id")
        res = state.get_resource(res_id) if res_id else None

        if action.get("cost_override_inr") is not None:
            total_cost += float(action["cost_override_inr"])
        elif res and res.resource_id not in charged_resources:
            total_cost += float(res.activation_cost_inr)
            charged_resources.add(res.resource_id)

        act_time = 0.0
        if action.get("delay_minutes") is not None:
            act_time = float(action["delay_minutes"])
        if res:
            act_time = max(act_time, float(res.activation_time_minutes))
        max_activation_time = max(max_activation_time, act_time)

        # Single-action capacity validation against the referenced resource
        req_cap = action.get("allocated_attendees")
        if req_cap is None:
            req_cap = action.get("allocated_quantity")
        if req_cap is not None and res is not None and res.capacity > 0:
            action_sessions = int(action.get("sessions") or split_sessions)
            concurrent_demand = float(req_cap) / max(1, action_sessions)
            # Only emit single-action capacity violation if not already covered by double-allocation
            already_double = any(
                v["type"] == "DOUBLE_ALLOCATION" and v.get("resource_id") == res.resource_id
                for v in violations
            )
            if not already_double:
                cap_unit = "attendees" if action.get("allocated_attendees") is not None else "units"
                violations.extend(
                    check_capacity_constraint(
                        required_capacity=concurrent_demand,
                        available_capacity=res.capacity,
                        resource_id=res.resource_id,
                        unit=cap_unit,
                    )
                )

    # Budget check
    violations.extend(
        check_budget_constraint(
            available_budget_inr=state.remaining_emergency_budget(),
            recovery_cost_inr=total_cost,
        )
    )

    # Time check
    violations.extend(
        check_time_constraint(
            required_time_minutes=max_activation_time,
            available_time_minutes=state.time_until_event_minutes,
        )
    )

    # Dependency satisfaction check
    violations.extend(check_dependency_constraint(state, normalized, graph=graph))

    return {
        "is_feasible": len(violations) == 0,
        "violations": violations,
        "estimated_cost_inr": round(total_cost, 2),
        "activation_time_minutes": round(max_activation_time, 2),
        "warnings": warnings,
    }
