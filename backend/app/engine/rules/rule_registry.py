"""Dynamic registry mapping arrangement types/attributes to operational rules."""

from __future__ import annotations

from typing import Any

from app.engine.rules.availability_rule import AvailabilityRule
from app.engine.rules.base_rule import BaseRule, RuleEvaluation
from app.engine.rules.capacity_rule import CapacityRule
from app.engine.rules.inventory_rule import InventoryRule
from app.engine.rules.power_rule import PowerRule
from app.engine.rules.schedule_rule import ScheduleRule
from app.engine.rules.staffing_rule import StaffingRule


class RuleRegistry:
    """Selects and executes applicable Strategy rules for any arrangement."""

    def __init__(self) -> None:
        self._rules: dict[str, BaseRule] = {
            "availability": AvailabilityRule(),
            "capacity": CapacityRule(),
            "inventory": InventoryRule(),
            "power": PowerRule(),
            "staffing": StaffingRule(),
            "schedule": ScheduleRule(),
        }

        self._type_mapping: dict[str, list[str]] = {
            "venue": ["availability", "capacity", "schedule"],
            "infrastructure": ["availability", "capacity", "power", "schedule"],
            "vendor": ["availability", "inventory", "staffing", "schedule"],
            "food": ["availability", "inventory", "staffing", "power"],
            "merchandise": ["availability", "inventory", "staffing"],
            "power": ["availability", "power", "capacity"],
            "resource": ["availability", "capacity", "power"],
            "activity": ["availability", "schedule", "capacity"],
            "entertainment": ["availability", "schedule", "power"],
            "audience": ["availability", "capacity", "staffing"],
            "transportation": ["availability", "capacity", "schedule"],
            "winter_prep": ["availability", "capacity", "power"],
            "staffing": ["availability", "staffing"],
            "decor": ["availability", "schedule"],
            "attractions": ["availability", "capacity", "power"],
            "vip_cabin": ["availability", "capacity", "power", "staffing"],
        }

    def get_rules_for_node(self, node: Any) -> list[BaseRule]:
        """Return applicable rules for the given NodeState."""
        keys: list[str] = list(
            self._type_mapping.get(
                (node.type or "arrangement").lower(),
                ["availability", "capacity", "schedule"],
            )
        )
        attrs = node.attributes or {}
        if "stock" in attrs and "inventory" not in keys:
            keys.append("inventory")
        if "power_demand_kva" in attrs and "power" not in keys:
            keys.append("power")
        if "staff_required" in attrs and "staffing" not in keys:
            keys.append("staffing")
        return [self._rules[k] for k in keys if k in self._rules]

    def evaluate_node(self, node: Any, state: Any) -> list[RuleEvaluation]:
        """Evaluate every applicable rule for a node and return results."""
        return [rule.evaluate(node, state) for rule in self.get_rules_for_node(node)]


default_rule_registry = RuleRegistry()
