"""Batch scenario execution ('Run All Failure Scenarios') and critical dependency ranking."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Optional

from app.engine.graph.graph_builder import MultiDiGraph, build_graph
from app.engine.scoring.vulnerability_ranker import rank_vulnerabilities
from app.engine.simulation.simulator import run_simulation
from app.engine.simulation.snapshot import SimulationSnapshot
from app.utils.datetime_utils import utc_now_iso


def identify_critical_dependencies(
    graph: MultiDiGraph,
    results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Aggregate average impact and downstream dependent counts per target node."""
    impacts_by_node: dict[str, list[float]] = defaultdict(list)
    for res in results:
        target = res.get("target_node") or res.get("root_cause")
        if target:
            impacts_by_node[target].append(float(res.get("impact_score", 0)))

    critical: list[dict[str, Any]] = []
    for node_id, scores in impacts_by_node.items():
        label = graph.nodes[node_id].get("label", node_id) if graph.has_node(node_id) else node_id
        # Unique downstream reachability count
        visited: set[str] = {node_id}
        stack = [node_id]
        while stack:
            cur = stack.pop()
            if graph.has_node(cur):
                for _, tgt in graph.out_edges(cur):
                    if tgt not in visited:
                        visited.add(tgt)
                        stack.append(tgt)
        dependent_count = max(0, len(visited) - 1)
        avg_impact = round(sum(scores) / len(scores), 1)
        critical.append(
            {
                "node_id": node_id,
                "label": label,
                "dependent_count": dependent_count,
                "avg_impact": avg_impact,
            }
        )

    critical.sort(key=lambda item: (-item["avg_impact"], -item["dependent_count"], item["node_id"]))
    return critical[:5]


def rank_scenarios(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Rank batch scenario results by simulated impact score descending."""
    return rank_vulnerabilities(results)


def run_all_scenarios(
    event: Any,
    scenarios: list[dict[str, Any]],
    graph: Optional[MultiDiGraph] = None,
) -> tuple[dict[str, Any], list[tuple[dict[str, Any], SimulationSnapshot]]]:
    """Run every scenario from an independent clean baseline with zero state leakage."""
    dep_graph = graph if graph is not None else build_graph(event)
    event_id = dep_graph.graph.get("event_id", "evt_unknown")
    raw_items: list[dict[str, Any]] = []
    full_runs: list[tuple[dict[str, Any], SimulationSnapshot]] = []

    for sc in scenarios:
        scenario_type = sc.get("id") or sc.get("type") or "custom"
        target = sc.get("default_target_node") or sc.get("target_node")
        if target and not dep_graph.has_node(target):
            target = None
        payload = {
            "type": scenario_type,
            "label": sc.get("label") or scenario_type.replace("_", " ").title(),
            "target_node": target,
            "severity": sc.get("default_severity", sc.get("severity", 80)),
            "cause": sc.get("description") or sc.get("cause") or "",
        }
        sim_result, snapshot = run_simulation(event, payload, graph=dep_graph)
        full_runs.append((sim_result, snapshot))

        affected_nodes = (
            (0 if sim_result["node_statuses"].get(sim_result["root_cause"]) == "recovering" else 1)
            + len(sim_result["directly_affected"])
            + len(sim_result["indirectly_affected"])
        )
        raw_items.append(
            {
                "simulation_id": sim_result["simulation_id"],
                "scenario_type": scenario_type,
                "scenario_label": sc.get("label") or sim_result["scenario"]["label"],
                "category": sc.get("category", "General"),
                "target_node": sim_result["root_cause"],
                "impact_score": sim_result["impact_score"],
                "severity": sim_result["severity_label"],
                "affected_nodes": affected_nodes,
                "affected_attendees": sim_result["affected_attendees"],
                "schedule_delay_minutes": sim_result["schedule_delay_minutes"],
            }
        )

    ranked = rank_scenarios(raw_items)
    critical_deps = identify_critical_dependencies(dep_graph, ranked)
    summary = {
        "event_id": event_id,
        "executed_at": utc_now_iso(),
        "total_scenarios": len(ranked),
        "critical_dependencies": critical_deps,
        "results": ranked,
    }
    return summary, full_runs
