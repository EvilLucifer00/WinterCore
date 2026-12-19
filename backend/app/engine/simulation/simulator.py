"""Main standalone simulation controller (independent of FastAPI and DB)."""

from __future__ import annotations

from typing import Any, Optional

from app.engine.graph.graph_builder import MultiDiGraph, build_graph
from app.engine.rules.rule_registry import default_rule_registry
from app.engine.scoring.impact_calculator import evaluate_state_impact
from app.engine.simulation.action_executor import apply_recovery_actions
from app.engine.simulation.event_logger import SimulationEventLogger
from app.engine.simulation.failure_injector import inject_failure
from app.engine.simulation.propagation import propagate_failure
from app.engine.simulation.snapshot import (
    SimulationSnapshot,
    create_snapshot,
    restore_snapshot,
)
from app.engine.simulation.state import SimulationState
from app.utils.datetime_utils import utc_now_iso
from app.utils.id_generator import generate_id


def run_baseline(
    event: Any,
    graph: Optional[MultiDiGraph] = None,
) -> tuple[MultiDiGraph, SimulationState]:
    """Build dependency graph and clean healthy baseline SimulationState."""
    dep_graph = graph if graph is not None else build_graph(event)
    state = SimulationState.from_event_and_graph(event, dep_graph)
    return dep_graph, state


def run_simulation(
    event: Any,
    scenario: dict[str, Any],
    graph: Optional[MultiDiGraph] = None,
    simulation_id: Optional[str] = None,
) -> tuple[dict[str, Any], SimulationSnapshot]:
    """Execute complete failure simulation and capture an immutable failure snapshot."""
    sim_id = simulation_id or generate_id("sim")
    dep_graph, state = run_baseline(event, graph=graph)
    logger = SimulationEventLogger(sim_id)

    target_node_id, _ = inject_failure(state, scenario, logger=logger)
    prop = propagate_failure(dep_graph, state, target_node_id, logger=logger)

    # Evaluate dynamic operational rules across affected nodes to record shortages
    for nid, node in state.nodes.items():
        if node.status != "healthy":
            evaluations = default_rule_registry.evaluate_node(node, state)
            for ev in evaluations:
                if not ev.passed and ev.shortage > 0 and ev.rule_name in (
                    "inventory_rule",
                    "power_rule",
                    "staffing_rule",
                ):
                    already = any(
                        s["resource"].lower().startswith(node.label.lower())
                        for s in state.resource_shortages
                    )
                    if not already:
                        state.add_shortage(
                            f"{node.label} ({ev.unit})",
                            required=ev.required,
                            available=ev.available,
                            unit=ev.unit,
                        )

    impact = evaluate_state_impact(state)
    total_affected = 1 + len(prop["directly_affected"]) + len(prop["indirectly_affected"])
    if state.nodes[target_node_id].status == "recovering":
        total_affected = 0

    logger.log(
        phase="summary",
        node_id=None,
        status=None,
        edge_ids=[],
        event_type="SIMULATION_COMPLETED",
        message=(
            f"Impact assessment completed — Score {impact['score']}/100 "
            f"({impact['severity_label']}), {total_affected} nodes impacted"
        ),
    )

    state.logs = logger.entries
    snapshot_id = f"snap_{sim_id}"
    snapshot = create_snapshot(
        state=state,
        simulation_id=sim_id,
        snapshot_id=snapshot_id,
        metadata={
            "scenario": state.scenario,
            "graph": dep_graph,
            "occasion": event.get("occasion", "") if isinstance(event, dict) else getattr(event, "occasion", ""),
        },
    )

    available_resources = [
        f"{r.name} ({int(r.capacity)} cap)" if r.capacity > 0 else r.name
        for r in state.resources.values()
        if r.available
    ]

    result = {
        "simulation_id": sim_id,
        "event_id": state.event_id,
        "status": "completed",
        "scenario": state.scenario,
        "root_cause": target_node_id,
        "directly_affected": prop["directly_affected"],
        "indirectly_affected": prop["indirectly_affected"],
        "affected_edge_ids": prop["affected_edge_ids"],
        "node_statuses": state.get_node_statuses(),
        "failure_paths": prop["failure_paths"],
        "impact_score": impact["score"],
        "severity_label": impact["severity_label"],
        "affected_attendees": impact["affected_attendees_count"],
        "schedule_delay_minutes": impact["schedule_delay_minutes"],
        "available_budget_inr": state.emergency_budget_inr,
        "available_resources": available_resources,
        "resource_shortages": state.resource_shortages,
        "impact_breakdown": impact,
        "snapshot_id": snapshot_id,
        "created_at": utc_now_iso(),
        "logs": logger.entries,
    }
    return result, snapshot


def simulate_recovery(
    graph: MultiDiGraph,
    snapshot: SimulationSnapshot,
    recovery_plan: Any,
) -> dict[str, Any]:
    """Execute a recovery plan on an independent clone of snapshot (never mutates snapshot)."""
    working_state = restore_snapshot(snapshot)
    actions = (
        recovery_plan.get("actions", [])
        if isinstance(recovery_plan, dict)
        else getattr(recovery_plan, "actions", [])
    )

    exec_result = apply_recovery_actions(graph, working_state, actions)
    impact = evaluate_state_impact(
        working_state,
        recovery_cost_inr=exec_result["estimated_cost_inr"],
    )
    disrupted = sum(
        1
        for st in working_state.get_node_statuses().values()
        if st in ("failed", "blocked", "degraded")
    )

    return {
        "snapshot_id": snapshot.snapshot_id,
        "impact_score": impact["score"],
        "severity_label": impact["severity_label"],
        "affected_attendees": impact["affected_attendees_count"],
        "disrupted_arrangements": disrupted,
        "schedule_delay_minutes": impact["schedule_delay_minutes"],
        "recovery_cost_inr": exec_result["estimated_cost_inr"],
        "activation_time_minutes": exec_result["activation_time_minutes"],
        "node_statuses": exec_result["node_statuses"],
        "activated_backup_nodes": exec_result["activated_backup_nodes"],
        "impact_breakdown": impact,
    }


def compare_simulations(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """Build structured before-vs-after recovery comparison metrics."""
    before_disrupted = int(
        before.get(
            "disrupted_arrangements",
            len(
                [
                    s
                    for s in before.get("node_statuses", {}).values()
                    if s in ("failed", "blocked", "degraded")
                ]
            ),
        )
    )
    after_disrupted = int(
        after.get(
            "disrupted_arrangements",
            len(
                [
                    s
                    for s in after.get("node_statuses", {}).values()
                    if s in ("failed", "blocked", "degraded")
                ]
            ),
        )
    )
    return {
        "before": {
            "impact_score": before.get("impact_score", 0),
            "affected_attendees": before.get("affected_attendees", 0),
            "disrupted_arrangements": before_disrupted,
            "schedule_delay_minutes": before.get("schedule_delay_minutes", 0),
            "recovery_cost_inr": before.get("recovery_cost_inr", 0),
        },
        "after": {
            "impact_score": after.get("impact_score", 0),
            "affected_attendees": after.get("affected_attendees", 0),
            "disrupted_arrangements": after_disrupted,
            "schedule_delay_minutes": after.get("schedule_delay_minutes", 0),
            "recovery_cost_inr": after.get("recovery_cost_inr", 0),
        },
    }
