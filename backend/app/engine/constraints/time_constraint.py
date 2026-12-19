"""Activation deadline / time constraint."""

from __future__ import annotations

from typing import Any


def check_time_constraint(
    required_time_minutes: float,
    available_time_minutes: float,
    resource_id: str | None = None,
) -> list[dict[str, Any]]:
    """Verify recovery activation finishes before event start deadline."""
    req = float(required_time_minutes or 0.0)
    avail = float(available_time_minutes or 0.0)
    if req > avail:
        shortage = round(req - avail, 2)
        return [
            {
                "type": "TIME_EXCEEDED",
                "required": round(req, 2),
                "available": round(avail, 2),
                "shortage": shortage,
                "unit": "min",
                "resource_id": resource_id,
                "message": (
                    f"Activation requires {req:.0f} min but only {avail:.0f} min "
                    f"remain before deadline (short by {shortage:.0f} min)."
                ),
            }
        ]
    return []
