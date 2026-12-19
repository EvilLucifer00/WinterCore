"""Power rule comparing electricity supply against demand."""

from __future__ import annotations

from typing import Any

from app.engine.rules.base_rule import BaseRule, RuleEvaluation
from app.utils.enums import NodeStatus


class PowerRule(BaseRule):
    name = "power_rule"

    def evaluate(self, node: Any, state: Any) -> RuleEvaluation:
        attrs = node.attributes or {}
        demand = float(node.allocated_resources.get("power_kva", attrs.get("power_demand_kva", 0.0)))
        if demand <= 0 and node.type not in ("power", "resource"):
            return RuleEvaluation(rule_name=self.name, passed=True, status=NodeStatus.HEALTHY)

        if node.type == "power" or "power" in node.node_id:
            supply = float(node.available_resources.get("power_kva", node.available_capacity or 0.0))
            required = float(node.required_capacity or demand)
        else:
            supply = float(node.available_resources.get("power_kva", state.available_power_kva))
            required = demand

        if required <= 0 or supply >= required:
            return RuleEvaluation(
                rule_name=self.name,
                passed=True,
                status=NodeStatus.HEALTHY,
                required=required,
                available=supply,
                shortage=0.0,
                unit="kVA",
            )

        shortage = required - supply
        status = NodeStatus.FAILED if supply <= 0 else NodeStatus.DEGRADED
        return RuleEvaluation(
            rule_name=self.name,
            passed=False,
            status=status,
            reason=(
                f"{node.label} power shortfall: {supply:.0f} kVA available vs "
                f"{required:.0f} kVA required (short by {shortage:.0f} kVA)."
            ),
            required=required,
            available=supply,
            shortage=shortage,
            unit="kVA",
        )
