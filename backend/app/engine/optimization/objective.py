"""Optimization objective weights for recovery resource allocation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class OptimizationObjective:
    """Linear objective weights balancing unresolved demand, cost, and delay."""

    unresolved_demand_weight: int = 1000
    cost_weight: int = 1
    activation_time_weight: int = 10
