"""Capacity rule comparing demand against available capacity."""

from __future__ import annotations

from typing import Any

from app.engine.rules.base_rule import BaseRule, RuleEvaluation
from app.utils.enums import NodeStatus


class CapacityRule(BaseRule):
    name = "capacity_rule"

    def evaluate(self, node: Any, state: Any) -> RuleEvaluation:
        required = float(node.required_capacity or 0.0)
        available = float(node.available_capacity or 0.0)
        if required <= 0:
            return RuleEvaluation(rule_name=self.name, passed=True, status=NodeStatus.HEALTHY)

        if available >= required:
            return RuleEvaluation(
                rule_name=self.name,
                passed=True,
                status=NodeStatus.HEALTHY,
                required=required,
                available=available,
                shortage=0.0,
                unit=str(node.attributes.get("unit", "attendees")),
            )

        shortage = required - available
        ratio = available / required if required > 0 else 0.0
        status = NodeStatus.FAILED if ratio <= 0.1 else NodeStatus.DEGRADED
        return RuleEvaluation(
            rule_name=self.name,
            passed=False,
            status=status,
            reason=(
                f"{node.label} capacity shortfall: {available:.0f} available vs "
                f"{required:.0f} required (short by {shortage:.0f})."
            ),
            required=required,
            available=available,
            shortage=shortage,
            unit=str(node.attributes.get("unit", "attendees")),
        )
