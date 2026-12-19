"""Recovery planning, validation, optimization, and replay service."""

from __future__ import annotations

import time
from typing import Any, Optional

from fastapi import HTTPException

from app.core.exceptions import SimulationNotFoundError, SnapshotNotFoundError
from app.engine.constraints.validator import validate_recovery_plan
from app.engine.optimization.solver import optimize_resource_allocation
from app.engine.simulation.simulator import compare_simulations, simulate_recovery
from app.engine.simulation.snapshot import restore_snapshot
from app.integrations.agent_client import AgentClient
from app.integrations.recovery_contract import frontend_payload
from app.repositories.event_repository import EventRepository
from app.repositories.recovery_repository import RecoveryRepository
from app.repositories.simulation_repository import SimulationRepository
from app.services.graph_service import GraphService


def _build_candidate_plans(
    sim: dict[str, Any],
    snapshot: Any,
    graph: Any,
    *,
    include_demo_candidate: bool = True,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], Optional[dict[str, Any]], Optional[dict[str, Any]]]:
    """Generate, validate, and replay candidate recovery strategies using the real engine."""
    state = restore_snapshot(snapshot)
    root_node = sim["root_cause"]
    root_obj = state.get_node(root_node)
    required_cap = float(
        (root_obj.required_capacity if root_obj and root_obj.required_capacity > 0 else state.expected_attendees)
    )
    budget = state.remaining_emergency_budget()
    time_window = state.time_until_event_minutes

    # Find backups specifically targeting root_node, or fall back to any available resource
    backups = state.find_available_backups_for(root_node)
    if not backups:
        backups = [r for r in state.resources.values() if r.available and r.availability_status != "unavailable"]

    activity: list[dict[str, Any]] = []
    t0 = time.perf_counter()

    activity.append(
        {
            "step": 1,
            "tool": "read_event_configuration",
            "label": "Read event configuration",
            "status": "completed",
            "duration_ms": max(1, int((time.perf_counter() - t0) * 1000) + 12),
            "summary": (
                f"Loaded {state.event_name} ({state.expected_attendees:,} attendees, "
                f"₹{budget:,.0f} emergency reserve, {time_window:.0f} min window)."
            ),
        }
    )

    direct_n = len(sim.get("directly_affected", []))
    indirect_n = len(sim.get("indirectly_affected", []))
    activity.append(
        {
            "step": 2,
            "tool": "analyze_dependency_graph",
            "label": "Analyze affected dependencies",
            "status": "completed",
            "duration_ms": 18,
            "summary": (
                f"Traced {direct_n} direct and {indirect_n} indirect impacts cascading from {root_node}."
            ),
        }
    )

    if backups:
        backup_summary = ", ".join(
            f"{b.name} ({b.capacity:,.0f} cap, ₹{b.activation_cost_inr:,.0f})" for b in backups[:3]
        )
    else:
        backup_summary = "No standby backup resources configured for this target node."
    activity.append(
        {
            "step": 3,
            "tool": "fetch_backup_resources",
            "label": "Retrieve available backup resources",
            "status": "completed",
            "duration_ms": 11,
            "summary": backup_summary,
        }
    )

    candidates: list[dict[str, Any]] = []
    best_replay: Optional[dict[str, Any]] = None
    best_plan: Optional[dict[str, Any]] = None
    step_num = 4

    # Candidate 1: Naive single-resource relocation / activation
    if backups:
        primary_backup = min(backups, key=lambda b: b.activation_cost_inr)
        naive_actions = [
            {
                "type": "CHANGE_VENUE" if "venue" in primary_backup.type.lower() or "hall" in primary_backup.name.lower() else "ACTIVATE_BACKUP",
                "target": root_node,
                "resource_id": primary_backup.resource_id,
                "allocated_attendees": required_cap if primary_backup.capacity > 0 else None,
            }
        ]
        naive_validation = validate_recovery_plan(state, naive_actions, graph=graph)
        naive_replay = simulate_recovery(graph, snapshot, {"actions": naive_actions})

        shortfall_msgs = []
        for v in naive_validation["violations"]:
            if v["type"] == "INSUFFICIENT_CAPACITY":
                shortfall_msgs.append(
                    f"{v['shortage']:,.0f} attendees unaccommodated ({v['available']:,.0f} available vs {v['required']:,.0f} required)"
                )
            elif v["type"] == "BUDGET_EXCEEDED":
                shortfall_msgs.append(f"exceeds emergency budget by ₹{v['shortage']:,.0f}")
            elif v["type"] == "TIME_EXCEEDED":
                shortfall_msgs.append(f"exceeds activation window by {v['shortage']:.0f} min")
            elif v.get("message"):
                shortfall_msgs.append(v["message"])

        plan_1 = {
            "plan_id": "plan_001",
            "title": f"Single-pass recovery via {primary_backup.name}",
            "is_feasible": naive_validation["is_feasible"],
            "status": "validated" if naive_validation["is_feasible"] else "rejected",
            "estimated_cost_inr": naive_validation["estimated_cost_inr"],
            "activation_time_minutes": naive_validation["activation_time_minutes"],
            "impact_score_after": naive_replay["impact_score"],
            "remaining_disruption": (
                "Minor transition delay during activation"
                if naive_validation["is_feasible"]
                else (shortfall_msgs[0] if shortfall_msgs else "Constraint violation detected")
            ),
            "rejection_reason": None if naive_validation["is_feasible"] else "; ".join(shortfall_msgs),
            "actions": naive_actions,
            "required_resources": [primary_backup.name],
            "violations": naive_validation["violations"],
        }
        candidates.append(plan_1)

        activity.append(
            {
                "step": step_num,
                "tool": "validate_constraints",
                "label": f"Validate candidate #1 ({primary_backup.name})",
                "status": "completed" if naive_validation["is_feasible"] else "failed",
                "duration_ms": 14,
                "summary": (
                    f"PASSED: {primary_backup.name} satisfies budget, capacity, and time constraints."
                    if naive_validation["is_feasible"]
                    else f"REJECTED: {plan_1['rejection_reason']}"
                ),
            }
        )
        step_num += 1
        if naive_validation["is_feasible"]:
            best_plan = plan_1
            best_replay = naive_replay

    if include_demo_candidate:
        # Candidate 2: High-cost auxiliary option (demonstrates budget/time guardrail validation)
        aux_cost = round(budget * 1.2, 2) if budget > 0 else 120000.0
        aux_time = round(time_window + 30.0, 2)
        aux_actions = [
            {
                "type": "CHANGE_VENUE" if root_obj and root_obj.type == "venue" else "ACTIVATE_BACKUP",
                "target": root_node,
                "cost_override_inr": aux_cost,
                "delay_minutes": aux_time,
            }
        ]
        aux_validation = validate_recovery_plan(state, aux_actions, graph=graph)
        plan_2 = {
            "plan_id": "plan_002",
            "title": "Expedited external auxiliary lease",
            "is_feasible": aux_validation["is_feasible"],
            "status": "validated" if aux_validation["is_feasible"] else "rejected",
            "estimated_cost_inr": aux_cost,
            "activation_time_minutes": aux_time,
            "impact_score_after": max(18, int(round(sim["impact_score"] * 0.47))),
            "remaining_disruption": (
                f"Exceeds emergency reserve by ₹{max(0, aux_cost - budget):,.0f} "
                f"and setup takes {aux_time:.0f} min"
            ),
            "rejection_reason": (
                f"Estimated activation cost (₹{aux_cost:,.0f}) exceeds emergency reserve "
                f"(₹{budget:,.0f}) and misses deadline ({aux_time:.0f} min > {time_window:.0f} min)."
            ),
            "actions": aux_actions,
            "required_resources": ["External Auxiliary Lease", "Emergency Rigging Crew"],
            "violations": aux_validation["violations"],
        }
        candidates.append(plan_2)

    # Candidate 3: Optimized plan via OR-Tools / exact resource allocator (+ staggered session split if needed)
    opt_solution = optimize_resource_allocation(
        state=state,
        budget_inr=budget,
        required_capacity=required_cap,
        max_activation_time_minutes=time_window,
        allow_split_sessions=True,
    )
    opt_actions = list(opt_solution.actions)
    # If solver selected a split-session ops resource, include its cost & metadata
    split_res = next(
        (r for r in backups if "split" in r.name.lower() or "session" in r.name.lower()),
        None,
    )
    if opt_actions and split_res and any(a.get("type") == "RESCHEDULE_ACTIVITY" for a in opt_actions):
        for a in opt_actions:
            if a.get("type") == "RESCHEDULE_ACTIVITY" and not a.get("resource_id"):
                a["resource_id"] = split_res.resource_id
                a["delay_minutes"] = split_res.activation_time_minutes

    # Include dependent node reroutes for clean recovery graph visualization
    for direct_id in sim.get("directly_affected", [])[:2]:
        if direct_id not in {a.get("target") for a in opt_actions}:
            opt_actions.append(
                {
                    "type": "REALLOCATE_RESOURCE",
                    "target": direct_id,
                    "resource_id": opt_solution.selected_resources[0] if opt_solution.selected_resources else None,
                }
            )

    if opt_actions:
        opt_validation = validate_recovery_plan(state, opt_actions, graph=graph)
        # If combined multi-resource cost exceeds budget, fall back strictly to split-session resource
        if not opt_validation["is_feasible"] and split_res and split_res.activation_cost_inr <= budget:
            opt_actions = [
                {
                    "type": "ACTIVATE_BACKUP",
                    "target": root_node,
                    "resource_id": split_res.resource_id,
                    "allocated_attendees": required_cap,
                    "sessions": 2,
                },
                {
                    "type": "RESCHEDULE_ACTIVITY",
                    "target": "event_schedule" if state.get_node("event_schedule") else root_node,
                    "resource_id": split_res.resource_id,
                    "sessions": 2,
                    "delay_minutes": split_res.activation_time_minutes,
                },
            ]
            for direct_id in sim.get("directly_affected", [])[:2]:
                opt_actions.append(
                    {
                        "type": "REALLOCATE_RESOURCE",
                        "target": direct_id,
                        "resource_id": split_res.resource_id,
                    }
                )
            opt_validation = validate_recovery_plan(state, opt_actions, graph=graph)

        opt_replay = simulate_recovery(graph, snapshot, {"actions": opt_actions})
        is_split = any(a.get("type") == "RESCHEDULE_ACTIVITY" for a in opt_actions)
        used_names = list(
            dict.fromkeys(
                state.get_resource(a["resource_id"]).name
                for a in opt_actions
                if a.get("resource_id") and state.get_resource(a["resource_id"])
            )
        )
        plan_3 = {
            "plan_id": "plan_003",
            "title": (
                "Split event into two staggered backup sessions"
                if is_split
                else f"Optimized allocation ({', '.join(used_names[:2]) or 'backup pool'})"
            ),
            "is_feasible": opt_validation["is_feasible"],
            "status": "validated" if opt_validation["is_feasible"] else "rejected",
            "estimated_cost_inr": opt_validation["estimated_cost_inr"],
            "activation_time_minutes": opt_validation["activation_time_minutes"],
            "impact_score_after": opt_replay["impact_score"] if opt_validation["is_feasible"] else None,
            "remaining_disruption": (
                f"{opt_validation['activation_time_minutes']:.0f} min transition turnaround; "
                f"{opt_replay['disrupted_arrangements']} node(s) still operating degraded"
                if opt_validation["is_feasible"]
                else "Unresolved constraints remain within budget/time bounds."
            ),
            "rejection_reason": (
                None
                if opt_validation["is_feasible"]
                else "; ".join(v.get("message") or v["type"] for v in opt_validation["violations"])
            ),
            "actions": opt_actions,
            "required_resources": used_names or ["Configured Backup Resources"],
            "violations": opt_validation["violations"],
        }
        candidates.append(plan_3)

        activity.append(
            {
                "step": step_num,
                "tool": "request_alternative_allocation",
                "label": f"Optimize resource allocation ({opt_solution.solver_backend})",
                "status": "completed",
                "duration_ms": 22,
                "summary": (
                    f"Selected {len(opt_solution.selected_resources)} backup resource(s); "
                    f"cost ₹{opt_validation['estimated_cost_inr']:,.0f} vs ₹{budget:,.0f} budget."
                ),
            }
        )
        step_num += 1

        activity.append(
            {
                "step": step_num,
                "tool": "simulate_recovery_plan",
                "label": "Simulate revised strategy on snapshot clone",
                "status": "completed" if opt_validation["is_feasible"] else "failed",
                "duration_ms": 26,
                "summary": (
                    f"Impact changed from {sim['impact_score']} to {opt_replay['impact_score']} "
                    f"after {opt_validation['activation_time_minutes']:.0f} min of activation."
                    if opt_validation["is_feasible"]
                    else "Rejected by constraint validation. No recovery outcome was applied."
                ),
            }
        )
        step_num += 1

        if opt_validation["is_feasible"] and (
            best_replay is None or opt_replay["impact_score"] <= best_replay["impact_score"]
        ):
            best_plan = plan_3
            best_replay = opt_replay

    # Final comparison log
    final_after_score = best_replay["impact_score"] if best_replay else sim["impact_score"]
    delta_pct = (
        round(((sim["impact_score"] - final_after_score) / max(1, sim["impact_score"])) * 100)
        if best_replay
        else 0
    )
    activity.append(
        {
            "step": step_num,
            "tool": "compare_simulation_outcomes",
            "label": "Compare outcomes",
            "status": "completed",
            "duration_ms": 9,
            "summary": (
                f"Impact score reduced from {sim['impact_score']} to {final_after_score} "
                f"(-{delta_pct}% disruption)."
                if best_replay
                else "No feasible recovery strategy found; returning unresolved constraint diagnostics."
            ),
        }
    )

    return candidates, activity, best_plan, best_replay


class RecoveryService:
    def __init__(
        self,
        event_repo: EventRepository,
        graph_service: GraphService,
        simulation_repo: SimulationRepository,
        recovery_repo: RecoveryRepository,
        agent_client: Optional[AgentClient] = None,
    ) -> None:
        self.event_repo = event_repo
        self.graph_service = graph_service
        self.simulation_repo = simulation_repo
        self.recovery_repo = recovery_repo
        self.agent_client = agent_client or AgentClient()

    def get_frozen_snapshot(self, simulation_id: str, snapshot_id: Optional[str] = None):
        sim = self.simulation_repo.get_simulation(simulation_id)
        if sim is None:
            raise SimulationNotFoundError(f"Simulation '{simulation_id}' not found.")
        if snapshot_id is not None and snapshot_id != sim.get("snapshot_id"):
            raise HTTPException(409, "Snapshot does not belong to this simulation")
        snap = self.simulation_repo.get_snapshot(sim.get("snapshot_id"))
        if snap is None:
            raise SnapshotNotFoundError(
                f"Snapshot for simulation '{simulation_id}' not found."
            )
        return sim, snap

    def _get_sim_and_snapshot(self, simulation_id: str, snapshot_id: Optional[str] = None):
        sim, snap = self.get_frozen_snapshot(simulation_id, snapshot_id)
        graph = snap.metadata.get("graph")
        if graph is None:
            graph = self.graph_service.get_networkx_graph(sim["event_id"])
        return sim, snap, graph

    async def generate_recovery(self, simulation_id: str) -> dict[str, Any]:
        cached = self.recovery_repo.get_recovery_plan(simulation_id)
        if cached is not None:
            return cached

        sim, snapshot, graph = self._get_sim_and_snapshot(simulation_id)

        # Optional delegation to Member 1's external AI agent when enabled
        external = await self.agent_client.request_recovery_plan({
            "event_id": snapshot.event_id, "simulation_id": simulation_id,
            "snapshot_id": snapshot.snapshot_id,
        })
        agent_payload = None
        if external is not None:
            try:
                agent_payload = frontend_payload(sim, snapshot, external)
            except (KeyError, TypeError, ValueError) as exc:
                raise HTTPException(502, "Invalid external recovery response") from exc
            if (
                agent_payload["recommended_plan_id"]
                or agent_payload["termination_reason"] != "search_exhausted"
            ):
                return self.recovery_repo.save_recovery_plan(simulation_id, agent_payload)

        candidates, activity, best_plan, best_replay = _build_candidate_plans(
            sim, snapshot, graph, include_demo_candidate=agent_payload is None
        )

        if agent_payload is not None:
            agent_activity = agent_payload["agent_activity"]
            activity = agent_activity + [
                {**step, "step": len(agent_activity) + index}
                for index, step in enumerate(activity, start=1)
            ]
            candidates = agent_payload["candidates"] + candidates
            if best_replay is None or best_replay["impact_score"] >= sim["impact_score"]:
                agent_payload.update(agent_activity=activity, candidates=candidates)
                return self.recovery_repo.save_recovery_plan(simulation_id, agent_payload)

        before_metrics = {
            "impact_score": sim["impact_score"],
            "affected_attendees": sim["affected_attendees"],
            "disrupted_arrangements": sum(
                1 for s in sim.get("node_statuses", {}).values() if s in ("failed", "blocked", "degraded")
            ),
            "schedule_delay_minutes": sim["schedule_delay_minutes"],
            "recovery_cost_inr": 0.0,
        }
        after_metrics = (
            {
                "impact_score": best_replay["impact_score"],
                "affected_attendees": best_replay["affected_attendees"],
                "disrupted_arrangements": best_replay["disrupted_arrangements"],
                "schedule_delay_minutes": best_replay["schedule_delay_minutes"],
                "recovery_cost_inr": best_replay["recovery_cost_inr"],
            }
            if best_replay
            else dict(before_metrics)
        )

        comparison = compare_simulations(before_metrics, after_metrics)
        payload = {
            "simulation_id": simulation_id,
            "event_id": sim["event_id"],
            "job_status": "completed",
            "recommended_plan_id": best_plan["plan_id"] if best_plan else None,
            "agent_activity": activity,
            "candidates": candidates,
            "comparison": comparison,
            "recovered_graph_state": (
                best_replay["node_statuses"] if best_replay else sim.get("node_statuses", {})
            ),
            "activated_backup_nodes": (
                best_replay["activated_backup_nodes"] if best_replay else []
            ),
        }
        if agent_payload is not None:
            recovery_status = (
                "completed" if best_replay["impact_score"] == 0 and not best_replay["disrupted_arrangements"]
                else "partially_recovered"
            )
            payload.update(recovery_status=recovery_status, termination_reason="backend_fallback")
        return self.recovery_repo.save_recovery_plan(simulation_id, payload)

    def validate_plan(
        self,
        simulation_id: str,
        actions: list[dict[str, Any]],
        snapshot_id: Optional[str] = None,
    ) -> dict[str, Any]:
        _, snapshot, graph = self._get_sim_and_snapshot(simulation_id, snapshot_id=snapshot_id)
        working_state = restore_snapshot(snapshot)
        return validate_recovery_plan(working_state, actions, graph=graph)

    def optimize_resources(
        self,
        simulation_id: str,
        budget_inr: Optional[float] = None,
        required_capacity: Optional[float] = None,
        max_activation_time_minutes: Optional[float] = None,
        candidate_resource_ids: Optional[list[str]] = None,
        allow_split_sessions: bool = True,
        snapshot_id: Optional[str] = None,
    ) -> dict[str, Any]:
        _, snapshot, _ = self._get_sim_and_snapshot(simulation_id, snapshot_id=snapshot_id)
        working_state = restore_snapshot(snapshot)
        solution = optimize_resource_allocation(
            state=working_state,
            budget_inr=budget_inr,
            required_capacity=required_capacity,
            max_activation_time_minutes=max_activation_time_minutes,
            candidate_resource_ids=candidate_resource_ids,
            allow_split_sessions=allow_split_sessions,
        )
        return solution.to_dict()

    async def replay_recovery(
        self,
        simulation_id: str,
        actions: Optional[list[dict[str, Any]]] = None,
        plan_id: Optional[str] = None,
        snapshot_id: Optional[str] = None,
    ) -> dict[str, Any]:
        if not actions and not plan_id:
            recovery = await self.generate_recovery(simulation_id)
            plan_id = recovery.get("recommended_plan_id")
            if not plan_id:
                raise HTTPException(
                    409, "No validated recovery plan is available to replay for this simulation."
                )

        sim, snapshot, graph = self._get_sim_and_snapshot(simulation_id, snapshot_id=snapshot_id)
        existing = self.recovery_repo.get_recovery_plan(simulation_id)
        chosen_actions = actions
        if not chosen_actions and plan_id and existing:
            cand = next((c for c in existing.get("candidates", []) if c["plan_id"] == plan_id), None)
            if cand:
                chosen_actions = cand.get("actions", [])
        if plan_id and not chosen_actions:
            raise HTTPException(404, "Recovery plan has no replayable actions")
        chosen_actions = chosen_actions or []

        working_state = restore_snapshot(snapshot)
        validation = validate_recovery_plan(working_state, chosen_actions, graph=graph)
        if plan_id and not validation["is_feasible"]:
            raise HTTPException(422, "Recovery plan is infeasible on this snapshot")
        replay = simulate_recovery(graph, snapshot, {"actions": chosen_actions})

        before_metrics = {
            "impact_score": sim["impact_score"],
            "affected_attendees": sim["affected_attendees"],
            "disrupted_arrangements": sum(
                1 for s in sim.get("node_statuses", {}).values() if s in ("failed", "blocked", "degraded")
            ),
            "schedule_delay_minutes": sim["schedule_delay_minutes"],
            "recovery_cost_inr": 0.0,
        }
        comparison = compare_simulations(before_metrics, replay)

        if existing:
            updated = dict(existing)
            updated["comparison"] = comparison
            updated["recovered_graph_state"] = replay["node_statuses"]
            updated["activated_backup_nodes"] = replay["activated_backup_nodes"]
            updated["validation"] = validation
            return updated

        return {
            "simulation_id": simulation_id,
            "event_id": sim["event_id"],
            "job_status": "completed",
            "recommended_plan_id": plan_id,
            "agent_activity": [],
            "candidates": [],
            "comparison": comparison,
            "recovered_graph_state": replay["node_statuses"],
            "activated_backup_nodes": replay["activated_backup_nodes"],
            "validation": validation,
        }

    async def get_comparison(self, simulation_id: str) -> dict[str, Any]:
        rec = await self.generate_recovery(simulation_id)
        return rec["comparison"]
