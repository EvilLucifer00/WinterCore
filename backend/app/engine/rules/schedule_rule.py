"""Schedule rule evaluating cumulative delays against operational deadlines."""

from __future__ import annotations

from typing import Any

from app.engine.rules.base_rule import BaseRule, RuleEvaluation
from app.utils.enums import NodeStatus


class ScheduleRule(BaseRule):
    name = "schedule_rule"

    def evaluate(self, node: Any, state: Any) -> RuleEvaluation:
        delay = float(node.delay_minutes or 0.0)
        deadline = float(
            node.attributes.get(
                "deadline_minutes",
                state.time_until_event_minutes or 120.0,
            )
        )
        if delay <= 0:
            return RuleEvaluation(rule_name=self.name, passed=True, status=NodeStatus.HEALTHY)

        if delay > deadline:
            return RuleEvaluation(
                rule_name=self.name,
                passed=False,
                status=NodeStatus.FAILED,
                reason=(
                    f"{node.label} delay ({delay:.0f} min) exceeds available window "
                    f"({deadline:.0f} min)."
                ),
                required=deadline,
                available=max(0.0, deadline - delay),
                shortage=delay - deadline,
                unit="minutes",
            )

        return RuleEvaluation(
            rule_name=self.name,
            passed=False,
            status=NodeStatus.DEGRADED,
            reason=f"{node.label} delayed by {delay:.0f} minutes.",
            required=0.0,
            available=delay,
            shortage=delay,
            unit="minutes",
        )
