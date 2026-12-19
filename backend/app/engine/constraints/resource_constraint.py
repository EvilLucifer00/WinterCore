"""Resource availability and double-allocation constraint."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from app.engine.simulation.state import SimulationState


def check_resource_constraint(
    state: SimulationState,
    actions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Ensure every referenced resource exists, is available, and is not over-allocated."""
    violations: list[dict[str, Any]] = []
    capacity_allocs: dict[str, float] = defaultdict(float)
    unit_uses: dict[str, int] = defaultdict(int)

    for action in actions:
        resource_id = action.get("resource_id")
        if not resource_id:
            continue
        res = state.get_resource(resource_id)
        if res is None:
            violations.append(
                {
                    "type": "RESOURCE_UNAVAILABLE",
                    "required": 1,
                    "available": 0,
                    "shortage": 1,
                    "unit": "resource",
                    "resource_id": resource_id,
                    "message": f"Referenced resource '{resource_id}' does not exist in event configuration.",
                }
            )
            continue
        if not res.available or res.availability_status == "unavailable" or res.available_quantity <= 0:
            violations.append(
                {
                    "type": "RESOURCE_UNAVAILABLE",
                    "required": 1,
                    "available": 0,
                    "shortage": 1,
                    "unit": "resource",
                    "resource_id": resource_id,
                    "message": f"Resource '{res.name}' is currently unavailable.",
                }
            )
            continue

        alloc_cap = float(action.get("allocated_attendees") or action.get("allocated_quantity") or 0.0)
        sessions = int(action.get("sessions") or 1)
        # Splitting into multiple staggered sessions divides concurrent load
        if sessions > 1 and alloc_cap > 0:
            effective_alloc = alloc_cap / sessions
        else:
            effective_alloc = alloc_cap

        if effective_alloc > 0:
            capacity_allocs[resource_id] += effective_alloc
        else:
            unit_uses[resource_id] += 1

    # Detect double-allocation exceeding capacity across multiple actions
    for resource_id, total_alloc in capacity_allocs.items():
        res = state.get_resource(resource_id)
        if res is None or res.capacity <= 0:
            continue
        # Only flag if multiple actions allocate the same resource beyond its capacity
        # (single-action capacity shortfalls are handled by check_capacity_constraint)
        count_for_res = sum(
            1
            for a in actions
            if a.get("resource_id") == resource_id
            and (a.get("allocated_attendees") or a.get("allocated_quantity"))
        )
        if total_alloc > res.capacity and count_for_res > 1:
            shortage = round(total_alloc - res.capacity, 2)
            violations.append(
                {
                    "type": "DOUBLE_ALLOCATION",
                    "required": round(total_alloc, 2),
                    "available": round(res.capacity, 2),
                    "shortage": shortage,
                    "unit": "capacity",
                    "resource_id": resource_id,
                    "message": (
                        f"Resource '{res.name}' allocated {total_alloc:,.0f} across "
                        f"{count_for_res} actions, exceeding capacity {res.capacity:,.0f}."
                    ),
                }
            )

    # Also detect unit-based over-allocation if quantity > 0
    for resource_id, uses in unit_uses.items():
        res = state.get_resource(resource_id)
        if res is None:
            continue
        # Allow a single venue/resource to support colocated rerouting actions unless it's explicitly single-use
        max_units = max(1.0, res.available_quantity)
        distinct_targets = {
            a.get("target")
            for a in actions
            if a.get("resource_id") == resource_id
            and not (a.get("allocated_attendees") or a.get("allocated_quantity"))
        }
        if len(distinct_targets) > max_units and res.type in ("equipment", "vendor", "staff", "vehicle"):
            violations.append(
                {
                    "type": "DOUBLE_ALLOCATION",
                    "required": float(len(distinct_targets)),
                    "available": max_units,
                    "shortage": float(len(distinct_targets) - max_units),
                    "unit": "units",
                    "resource_id": resource_id,
                    "message": (
                        f"Resource '{res.name}' assigned to {len(distinct_targets)} targets "
                        f"but only {max_units:.0f} unit(s) available."
                    ),
                }
            )

    return violations
