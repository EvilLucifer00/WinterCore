"""Availability rule checking vendor, venue, and service availability."""

from __future__ import annotations

from typing import Any

from app.engine.rules.base_rule import BaseRule, RuleEvaluation
from app.utils.enums import NodeStatus


class AvailabilityRule(BaseRule):
    name = "availability_rule"

    def evaluate(self, node: Any, state: Any) -> RuleEvaluation:
        if not node.available and not node.backup_active:
            return RuleEvaluation(
                rule_name=self.name,
                passed=False,
                status=NodeStatus.FAILED,
                reason=f"{node.label} is unavailable with no active backup.",
                required=1.0,
                available=0.0,
                shortage=1.0,
                unit="service",
            )
        if not node.available and node.backup_active:
            return RuleEvaluation(
                rule_name=self.name,
                passed=True,
                status=NodeStatus.RECOVERING,
                reason=f"{node.label} covered by active backup resource.",
                required=1.0,
                available=1.0,
                shortage=0.0,
                unit="service",
            )
        return RuleEvaluation(rule_name=self.name, passed=True, status=NodeStatus.HEALTHY)
