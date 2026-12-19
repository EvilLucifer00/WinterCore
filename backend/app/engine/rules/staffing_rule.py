"""Staffing rule checking assigned personnel/volunteers against requirement."""

from __future__ import annotations

from typing import Any

from app.engine.rules.base_rule import BaseRule, RuleEvaluation
from app.utils.enums import NodeStatus


class StaffingRule(BaseRule):
    name = "staffing_rule"

    def evaluate(self, node: Any, state: Any) -> RuleEvaluation:
        attrs = node.attributes or {}
        required = float(
            node.allocated_resources.get("staff", attrs.get("staff_required", 0.0))
        )
        if required <= 0:
            return RuleEvaluation(rule_name=self.name, passed=True, status=NodeStatus.HEALTHY)

        available = float(
            node.available_resources.get("staff", attrs.get("staff_available", state.available_staff))
        )
        if available >= required:
            return RuleEvaluation(
                rule_name=self.name,
                passed=True,
                status=NodeStatus.HEALTHY,
                required=required,
                available=available,
                shortage=0.0,
                unit="staff",
            )

        shortage = required - available
        status = NodeStatus.FAILED if available <= 0 else NodeStatus.DEGRADED
        return RuleEvaluation(
            rule_name=self.name,
            passed=False,
            status=status,
            reason=(
                f"{node.label} staffing shortage: {available:.0f} available vs "
                f"{required:.0f} required (short by {shortage:.0f})."
            ),
            required=required,
            available=available,
            shortage=shortage,
            unit="staff",
        )
