"""Map selected backup resources into executable RecoveryAction proposals."""

from __future__ import annotations

from typing import Any

from app.engine.simulation.state import ResourceState


def build_allocation_actions(
    selected_resources: list[ResourceState],
    target_node_id: str,
    required_capacity: float,
    allow_split_sessions: bool = True,
) -> list[dict[str, Any]]:
    """Generate concrete recovery actions respecting each resource's capacity."""
    actions: list[dict[str, Any]] = []
    remaining = max(0.0, float(required_capacity))

    for res in selected_resources:
        cap = float(res.capacity or 0.0)
        alloc = min(remaining, cap) if cap > 0 else remaining
        action_type = "CHANGE_VENUE" if "venue" in res.type.lower() or "hall" in res.name.lower() else "ACTIVATE_BACKUP"
        actions.append(
            {
                "type": action_type,
                "target": res.backup_for or target_node_id,
                "resource_id": res.resource_id,
                "allocated_attendees": round(alloc, 2) if alloc > 0 else None,
            }
        )
        remaining = max(0.0, remaining - alloc)

    # If still short and split sessions are permitted, append a reschedule action
    if remaining > 0 and allow_split_sessions and selected_resources:
        total_single_pass = sum(r.capacity for r in selected_resources)
        if total_single_pass > 0 and required_capacity <= total_single_pass * 2:
            actions.append(
                {
                    "type": "RESCHEDULE_ACTIVITY",
                    "target": "event_schedule",
                    "sessions": 2,
                    "delay_minutes": 30,
                    "allocated_attendees": round(required_capacity, 2),
                }
            )
    return actions
