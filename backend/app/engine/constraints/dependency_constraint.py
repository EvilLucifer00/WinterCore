"""Prerequisite dependency constraint check for recovery actions."""

from __future__ import annotations

from typing import Any, Optional

from app.engine.graph.graph_builder import MultiDiGraph
from app.engine.simulation.state import SimulationState
from app.utils.enums import NodeStatus


def check_dependency_constraint(
    state: SimulationState,
    actions: list[dict[str, Any]],
    graph: Optional[MultiDiGraph] = None,
) -> list[dict[str, Any]]:
    """Verify recovery targets exist and required prerequisites aren't completely omitted."""
    violations: list[dict[str, Any]] = []
    recovered_targets = {a.get("target") for a in actions if a.get("target")}

    for action in actions:
        target = action.get("target")
        if target and target not in state.nodes:
            violations.append(
                {
                    "type": "INVALID_ACTION",
                    "required": 1,
                    "available": 0,
                    "shortage": 1,
                    "unit": "node",
                    "message": f"Target node '{target}' does not exist in the event graph.",
                }
            )
            continue

        if graph is None or not target or not graph.has_node(target):
            continue

        # Only warn/reject when recovering a node whose required upstream is FAILED
        # and no action recovers or replaces that upstream node
        for src, _, _, data in graph.in_edges(target, keys=True, data=True):
            if not data.get("required", True):
                continue
            src_node = state.get_node(src)
            if (
                src_node
                and src_node.status == NodeStatus.FAILED.value
                and not src_node.backup_active
                and src not in recovered_targets
            ):
                violations.append(
                    {
                        "type": "DEPENDENCY_UNSATISFIED",
                        "required": 1,
                        "available": 0,
                        "shortage": 1,
                        "unit": "dependency",
                        "message": (
                            f"Cannot recover '{target}' while required prerequisite "
                            f"'{src}' remains failed."
                        ),
                    }
                )

    return violations
