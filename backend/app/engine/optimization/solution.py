"""Structured output representation for resource allocation optimization."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class OptimizationSolution:
    status: str
    is_optimal: bool
    is_feasible: bool
    solver_backend: str
    selected_resources: list[str] = field(default_factory=list)
    allocated_capacity: float = 0.0
    unresolved_demand: float = 0.0
    total_cost_inr: float = 0.0
    max_activation_time_minutes: float = 0.0
    actions: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "is_optimal": self.is_optimal,
            "is_feasible": self.is_feasible,
            "solver_backend": self.solver_backend,
            "selected_resources": list(self.selected_resources),
            "allocated_capacity": round(self.allocated_capacity, 2),
            "unresolved_demand": round(self.unresolved_demand, 2),
            "total_cost_inr": round(self.total_cost_inr, 2),
            "max_activation_time_minutes": round(self.max_activation_time_minutes, 2),
            "actions": list(self.actions),
            "notes": list(self.notes),
        }
