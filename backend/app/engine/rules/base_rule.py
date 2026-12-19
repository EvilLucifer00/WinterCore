"""Abstract base class and result dataclass for operational rules."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

from app.utils.enums import NodeStatus


@dataclass
class RuleEvaluation:
    rule_name: str
    passed: bool
    status: NodeStatus = NodeStatus.HEALTHY
    reason: Optional[str] = None
    shortage: float = 0.0
    required: float = 0.0
    available: float = 0.0
    unit: str = "units"
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseRule(ABC):
    """Strategy interface implemented by all operational rules."""

    name: str = "base_rule"

    @abstractmethod
    def evaluate(self, node: Any, state: Any) -> RuleEvaluation:
        """Evaluate operational readiness of a single node against simulation state."""
        raise NotImplementedError
