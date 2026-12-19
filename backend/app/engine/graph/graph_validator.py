"""Validation rules for SeasonForge dependency graphs."""

from __future__ import annotations

from typing import Any

from app.engine.graph.graph_analyzer import find_cycles, topological_sort_nodes
from app.engine.graph.graph_builder import MultiDiGraph
from app.utils.enums import VALID_DEPENDENCY_TYPES


def find_missing_dependencies(graph: MultiDiGraph) -> list[dict[str, Any]]:
    """Find edges referencing node IDs that are not present in the graph."""
    missing: list[dict[str, Any]] = list(graph.graph.get("missing_dependencies", []))
    node_ids = set(graph.nodes())
    for u, v, k, data in graph.edges(keys=True, data=True):
        if u not in node_ids or v not in node_ids:
            missing.append(
                {
                    "edge_id": data.get("id", k),
                    "source": u,
                    "target": v,
                    "type": data.get("type", "all_required"),
                }
            )
    return missing


def detect_invalid_cycles(graph: MultiDiGraph) -> list[list[str]]:
    """Detect unsupported circular dependencies (including self-dependencies)."""
    return find_cycles(graph)


def find_isolated_nodes(graph: MultiDiGraph) -> list[str]:
    """Return node IDs with zero incoming and zero outgoing dependencies."""
    isolated: list[str] = []
    for node_id in graph.nodes():
        if graph.in_degree(node_id) == 0 and graph.out_degree(node_id) == 0:
            isolated.append(node_id)
    return isolated


def validate_graph(graph: MultiDiGraph) -> dict[str, Any]:
    """Run all structural and semantic checks against a dependency MultiDiGraph."""
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Duplicate node IDs
    duplicates = graph.graph.get("duplicate_node_ids", [])
    if duplicates:
        errors.append(f"Duplicate node IDs detected: {', '.join(sorted(set(duplicates)))}.")

    # 2. Invalid capacities / negative numerical attributes
    for node_id, data in graph.nodes(data=True):
        attrs = data.get("attributes", {}) or {}
        for numeric_key in ("capacity", "stock", "quantity", "expected_demand"):
            val = attrs.get(numeric_key)
            if val is not None:
                try:
                    num = float(val)
                except (TypeError, ValueError):
                    errors.append(f"Node '{node_id}' has non-numeric {numeric_key}: {val!r}.")
                    continue
                if num < 0:
                    errors.append(f"Node '{node_id}' has negative {numeric_key}: {num}.")

    # 3. Missing endpoints
    missing = find_missing_dependencies(graph)
    for m in missing:
        errors.append(
            f"Edge '{m.get('edge_id')}' references unknown node(s): "
            f"{m.get('source')} -> {m.get('target')}."
        )

    # 4. Self-dependencies and unsupported dependency types
    for u, v, k, data in graph.edges(keys=True, data=True):
        edge_id = data.get("id", k)
        if u == v:
            errors.append(f'Self-dependency detected on "{u}".')
        dep_type = data.get("type", "all_required")
        if dep_type not in VALID_DEPENDENCY_TYPES:
            errors.append(f"Edge '{edge_id}' has unsupported dependency type '{dep_type}'.")

    # 5. Circular dependencies
    cycles = detect_invalid_cycles(graph)
    if cycles:
        non_self = [c for c in cycles if len(c) > 2]
        if non_self:
            cycle_str = " -> ".join(non_self[0])
            errors.append(
                f"Circular dependency detected in graph ({cycle_str}). "
                "Remove cycles before confirming."
            )

    # 6. Isolated nodes (warnings)
    isolated = find_isolated_nodes(graph)
    for node_id in isolated:
        label = graph.nodes[node_id].get("label", node_id)
        warnings.append(f'"{label}" has no incoming or outgoing dependencies.')

    # 7. Topological order if acyclic
    topo_order: list[str] = []
    if not cycles and not missing:
        try:
            topo_order = topological_sort_nodes(graph)
        except ValueError:
            pass

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "cycles": cycles,
        "isolated_nodes": isolated,
        "missing_dependencies": missing,
        "topological_order": topo_order,
    }
