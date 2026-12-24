"""Preventive resilience report generator service."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import SimulationNotFoundError
from app.repositories.event_repository import EventRepository
from app.repositories.recovery_repository import RecoveryRepository
from app.repositories.simulation_repository import SimulationRepository
from app.services.graph_service import GraphService
from app.services.recovery_service import RecoveryService
from app.utils.datetime_utils import utc_now_iso


class ReportService:
    def __init__(
        self,
        event_repo: EventRepository,
        graph_service: GraphService,
        simulation_repo: SimulationRepository,
        recovery_repo: RecoveryRepository,
        recovery_service: RecoveryService,
    ) -> None:
        self.event_repo = event_repo
        self.graph_service = graph_service
        self.simulation_repo = simulation_repo
        self.recovery_repo = recovery_repo
        self.recovery_service = recovery_service

    async def generate_report(self, simulation_id: str) -> dict[str, Any]:
        sim = self.simulation_repo.get_simulation(simulation_id)
        if sim is None:
            raise SimulationNotFoundError(f"Simulation '{simulation_id}' not found.")

        root_id = sim["root_cause"]
        snapshot = self.simulation_repo.get_snapshot_by_simulation(simulation_id)
        root_node = snapshot.state.get_node(root_id) if snapshot else None
        root_label = root_node.label if root_node else root_id

        cached = self.recovery_repo.get_report(simulation_id)
        if cached is not None:
            if cached["failure_scenario"]["root_cause"] != root_label:
                cached["failure_scenario"]["root_cause"] = root_label
                return self.recovery_repo.save_report(simulation_id, cached)
            return cached

        event = self.event_repo.get_event_by_id(sim["event_id"]) or {}
        recovery = await self.recovery_service.generate_recovery(simulation_id)
        graph = self.graph_service.get_graph(sim["event_id"])
        node_labels = {n["id"]: n.get("label", n["id"]) for n in graph.get("nodes", [])}

        strategies_evaluated = [
            {
                "title": cand["title"],
                "cost_inr": cand["estimated_cost_inr"],
                "status": "Recommended" if cand["is_feasible"] else "Rejected",
                "reason": cand.get("rejection_reason")
                or f"Satisfies budget and time constraints; lowers impact to {cand['impact_score_after']}/100.",
            }
            for cand in recovery.get("candidates", [])
        ]

        rec_plan_id = recovery.get("recommended_plan_id")
        rec_cand = next(
            (c for c in recovery.get("candidates", []) if c["plan_id"] == rec_plan_id),
            None,
        )

        recommended_strategy = {
            "title": rec_cand["title"] if rec_cand else "No feasible automated recovery",
            "required_contingency_budget_inr": rec_cand["estimated_cost_inr"] if rec_cand else 0,
            "activation_time_minutes": rec_cand["activation_time_minutes"] if rec_cand else 0,
            "residual_schedule_delay_minutes": recovery["comparison"]["after"]["schedule_delay_minutes"],
        }

        remaining_vulnerabilities: list[str] = []
        for nid, st in recovery.get("recovered_graph_state", {}).items():
            if st in ("degraded", "failed", "blocked", "warning"):
                remaining_vulnerabilities.append(
                    f"{node_labels.get(nid, nid)} remains in '{st}' state after primary recovery."
                )
        if not remaining_vulnerabilities:
            remaining_vulnerabilities.append(
                "No unresolved critical vulnerabilities remain under the recommended strategy."
            )

        checklist = [
            {
                "id": "chk_1",
                "task": f"Confirm standby retainer for backup covering {root_label}.",
                "priority": "Critical",
                "owner": "Operations Lead",
            },
            {
                "id": "chk_2",
                "task": f"Lock ₹{event.get('emergency_budget_inr', 100000):,.0f} liquid emergency reserve before event day.",
                "priority": "Critical",
                "owner": "Finance",
            },
            {
                "id": "chk_3",
                "task": "Rehearse backup activation handoff to stay within the setup time window.",
                "priority": "High",
                "owner": "Infrastructure Lead",
            },
            {
                "id": "chk_4",
                "task": "Verify secondary power generator fuel and automatic transfer switch.",
                "priority": "High",
                "owner": "Power & Utilities",
            },
            {
                "id": "chk_5",
                "task": "Prepare attendee SMS/notification templates for contingency schedule updates.",
                "priority": "Medium",
                "owner": "Audience Ops",
            },
        ]

        report = {
            "report_id": f"rep_{simulation_id}",
            "simulation_id": simulation_id,
            "event_id": sim["event_id"],
            "generated_at": utc_now_iso(),
            "event_summary": {
                "name": event.get("name", "Configured Event"),
                "occasion": str(event.get("occasion", "event")).replace("_", " ").title(),
                "location": event.get("location", "Unspecified Location"),
                "expected_attendees": int(event.get("expected_attendees", 0)),
                "total_budget_inr": float(event.get("budget_inr", 0)),
                "emergency_budget_inr": float(event.get("emergency_budget_inr", 0)),
                "arrangements_count": len(event.get("arrangements", [])) or len(graph.get("nodes", [])),
                "backups_count": len(event.get("resources", [])),
            },
            "failure_scenario": {
                "title": sim.get("scenario", {}).get("label", "Simulated Failure"),
                "root_cause": root_label,
                "direct_dependencies": [node_labels.get(nid, nid) for nid in sim.get("directly_affected", [])],
                "indirect_dependencies": [node_labels.get(nid, nid) for nid in sim.get("indirectly_affected", [])],
                "impact_score_before": recovery["comparison"]["before"]["impact_score"],
                "impact_score_after": recovery["comparison"]["after"]["impact_score"],
            },
            "strategies_evaluated": strategies_evaluated,
            "recommended_strategy": recommended_strategy,
            "remaining_vulnerabilities": remaining_vulnerabilities,
            "preventive_checklist": checklist,
        }
        return self.recovery_repo.save_report(simulation_id, report)
