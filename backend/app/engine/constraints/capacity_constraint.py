"""Alternative facility / backup capacity constraint."""

from __future__ import annotations

from typing import Any


def check_capacity_constraint(
    required_capacity: float,
    available_capacity: float,
    resource_id: str | None = None,
    unit: str = "attendees",
) -> list[dict[str, Any]]:
    """Verify selected backup facility can accommodate required demand."""
    req = float(required_capacity or 0.0)
    avail = float(available_capacity or 0.0)
    if req > avail:
        shortage = round(req - avail, 2)
        return [
            {
                "type": "INSUFFICIENT_CAPACITY",
                "required": round(req, 2),
                "available": round(avail, 2),
                "shortage": shortage,
                "unit": unit,
                "resource_id": resource_id,
                "message": (
                    f"Required capacity ({req:,.0f} {unit}) exceeds available "
                    f"capacity ({avail:,.0f} {unit}) by {shortage:,.0f} {unit}."
                ),
            }
        ]
    return []
