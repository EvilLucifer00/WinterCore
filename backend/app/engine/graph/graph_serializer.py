"""Convert MultiDiGraph dependency graphs to/from frontend JSON contracts."""

from __future__ import annotations

import copy
from typing import Any

from app.engine.graph.graph_builder import MultiDiGraph


def serialize_nodes(graph: MultiDiGraph) -> list[dict[str, Any]]:
    """Serialize graph nodes into frontend-ready JSON dicts."""
    nodes: list[dict[str, Any]] = []
    for node_id, data in graph.nodes(data=True):
        nodes.append(
            {
                "id": node_id,
                "label": data.get("label", node_id),
                "type": data.get("type", data.get("category", "arrangement")),
                "status": data.get("status", "healthy"),
                "priority": data.get("priority", "medium"),
                "attributes": copy.deepcopy(data.get("attributes", {}) or {}),
            }
        )
    return nodes


def serialize_edges(graph: MultiDiGraph) -> list[dict[str, Any]]:
    """Serialize graph edges into frontend-ready JSON dicts."""
    edges: list[dict[str, Any]] = []
    for u, v, k, data in graph.edges(keys=True, data=True):
        edge_dict: dict[str, Any] = {
            "id": data.get("id", str(k)),
            "source": u,
            "target": v,
            "type": data.get("type", "all_required"),
            "required": bool(data.get("required", True)),
        }
        for optional_key in ("condition", "min_capacity", "deadline_minutes", "metadata"):
            val = data.get(optional_key)
            if val is not None and (optional_key != "metadata" or val):
                edge_dict[optional_key] = copy.deepcopy(val)
        edges.append(edge_dict)
    return edges


def graph_to_json(graph: MultiDiGraph) -> dict[str, Any]:
    """Serialize entire MultiDiGraph into DependencyGraph contract JSON."""
    return {
        "event_id": graph.graph.get("event_id", "evt_unknown"),
        "nodes": serialize_nodes(graph),
        "edges": serialize_edges(graph),
    }


def json_to_graph(graph_data: dict[str, Any]) -> MultiDiGraph:
    """Reconstruct a MultiDiGraph from serialized JSON, preserving invalid refs for validation."""
    event_id = graph_data.get("event_id", "evt_unknown")
    graph = MultiDiGraph(event_id=event_id)
    graph.graph["missing_dependencies"] = []
    seen_ids: set[str] = set()
    duplicates: list[str] = []

    for node in graph_data.get("nodes", []):
        node_id = node["id"]
        if node_id in seen_ids:
            duplicates.append(node_id)
        seen_ids.add(node_id)
        graph.add_node(
            node_id,
            id=node_id,
            label=node.get("label", node_id),
            type=node.get("type", "arrangement"),
            category=node.get("category", node.get("type", "arrangement")),
            status=node.get("status", "healthy"),
            priority=node.get("priority", "medium"),
            available=node.get("status", "healthy") != "inactive",
            attributes=copy.deepcopy(node.get("attributes", {}) or {}),
        )
    graph.graph["duplicate_node_ids"] = duplicates

    for idx, edge in enumerate(graph_data.get("edges", []), start=1):
        src = edge.get("source")
        tgt = edge.get("target")
        eid = edge.get("id") or f"edge_{idx:03d}"
        if src not in seen_ids or tgt not in seen_ids:
            graph.graph["missing_dependencies"].append(
                {
                    "edge_id": eid,
                    "source": src,
                    "target": tgt,
                    "type": edge.get("type", "all_required"),
                }
            )
            continue
        attrs: dict[str, Any] = {
            "id": eid,
            "source": src,
            "target": tgt,
            "type": edge.get("type", "all_required"),
            "required": bool(edge.get("required", True)),
        }
        for optional_key in ("condition", "min_capacity", "deadline_minutes", "metadata"):
            if optional_key in edge and edge[optional_key] is not None:
                attrs[optional_key] = copy.deepcopy(edge[optional_key])
        graph.add_edge(src, tgt, key=eid, **attrs)

    return graph
