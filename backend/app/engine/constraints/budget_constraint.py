"""Emergency budget feasibility constraint."""

from __future__ import annotations

from typing import Any


def check_budget_constraint(
    available_budget_inr: float,
    recovery_cost_inr: float,
) -> list[dict[str, Any]]:
    """Verify recovery cost does not exceed emergency reserve."""
    avail = float(available_budget_inr or 0.0)
    cost = float(recovery_cost_inr or 0.0)
    if cost > avail:
        shortage = round(cost - avail, 2)
        return [
            {
                "type": "BUDGET_EXCEEDED",
                "required": round(cost, 2),
                "available": round(avail, 2),
                "shortage": shortage,
                "unit": "INR",
                "message": (
                    f"Recovery cost ({cost:,.0f} INR) exceeds emergency budget "
                    f"({avail:,.0f} INR) by {shortage:,.0f} INR."
                ),
            }
        ]
    return []
