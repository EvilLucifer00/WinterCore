"""Inventory rule calculating stock shortages for merchandise and catering."""

from __future__ import annotations

from typing import Any

from app.engine.rules.base_rule import BaseRule, RuleEvaluation
from app.utils.enums import NodeStatus


class InventoryRule(BaseRule):
    name = "inventory_rule"

    def evaluate(self, node: Any, state: Any) -> RuleEvaluation:
        attrs = node.attributes or {}
        if "stock" not in attrs and "inventory" not in node.available_resources:
            return RuleEvaluation(rule_name=self.name, passed=True, status=NodeStatus.HEALTHY)

        available_stock = float(
            node.available_resources.get("stock", attrs.get("stock", 0.0))
        )
        demand = float(
            node.allocated_resources.get(
                "expected_demand",
                attrs.get("expected_demand", node.required_capacity or 0.0),
            )
        )
        if demand <= 0 or available_stock >= demand:
            return RuleEvaluation(
                rule_name=self.name,
                passed=True,
                status=NodeStatus.HEALTHY,
                required=demand,
                available=available_stock,
                shortage=0.0,
                unit="units",
            )

        shortage = demand - available_stock
        status = NodeStatus.FAILED if available_stock <= 0 else NodeStatus.DEGRADED
        return RuleEvaluation(
            rule_name=self.name,
            passed=False,
            status=status,
            reason=(
                f"{node.label} stock shortage: {available_stock:.0f} units in stock "
                f"for {demand:.0f} demand (short by {shortage:.0f})."
            ),
            required=demand,
            available=available_stock,
            shortage=shortage,
            unit="units",
        )
