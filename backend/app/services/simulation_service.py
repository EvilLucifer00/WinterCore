"""Simulation orchestration service coordinating graph, engine, and persistence."""

from __future__ import annotations

from typing import Any, Optional

from app.core.config import get_settings
from app.core.exceptions import EventNotFoundError, InvalidScenarioError, SimulationNotFoundError
from app.engine.simulation.batch_simulator import run_all_scenarios
from app.engine.simulation.simulator import run_simulation
from app.observability.metrics import record_simulation
from app.observability.tracing import trace_span
from app.repositories.event_repository import EventRepository
from app.repositories.recovery_repository import RecoveryRepository
from app.repositories.simulation_repository import SimulationRepository
from app.services.graph_service import GraphService
from app.services.scenario_service import ScenarioService


class SimulationService:
    def __init__(
        self,
        event_repo: EventRepository,
        graph_service: GraphService,
        scenario_service: ScenarioService,
        simulation_repo: SimulationRepository,
        recovery_repo: RecoveryRepository,
    ) -> None:
        self.event_repo = event_repo
        self.graph_service = graph_service
        self.scenario_service = scenario_service
        self.simulation_repo = simulation_repo
        self.recovery_repo = recovery_repo

    def run_single_simulation(
        self,
        event_id: str,
        scenario_payload: dict[str, Any],
        simulation_id: Optional[str] = None,
    ) -> dict[str, Any]:
        event = self.event_repo.get_event_by_id(event_id)
        if event is None:
            raise EventNotFoundError(f"Event '{event_id}' not found.")

        graph = self.graph_service.get_networkx_graph(event_id)
        if graph.number_of_nodes() == 0:
            raise InvalidScenarioError("Event has no arrangements in its dependency graph.")

        with trace_span("simulation.run"):
            result, snapshot = run_simulation(
                event=event,
                scenario=scenario_payload,
                graph=graph,
                simulation_id=simulation_id,
            )

        self.simulation_repo.save_simulation(result, snapshot=snapshot)
        record_simulation()
        return result

    def run_batch(
        self,
        event_id: str,
        scenario_ids: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        event = self.event_repo.get_event_by_id(event_id)
        if event is None:
            raise EventNotFoundError(f"Event '{event_id}' not found.")

        scenarios = self.scenario_service.get_applicable_scenarios(event_id)
        if scenario_ids:
            wanted = set(scenario_ids)
            scenarios = [s for s in scenarios if s.get("id") in wanted]

        max_batch = get_settings().max_batch_scenarios
        if len(scenarios) > max_batch:
            raise InvalidScenarioError(
                f"Batch exceeds maximum allowed scenarios ({max_batch})."
            )

        graph = self.graph_service.get_networkx_graph(event_id)
        with trace_span("simulation.batch"):
            summary, full_runs = run_all_scenarios(event, scenarios, graph=graph)

        for sim_result, snapshot in full_runs:
            self.simulation_repo.save_simulation(sim_result, snapshot=snapshot)
            record_simulation()

        return summary

    def get_simulation(self, simulation_id: str) -> dict[str, Any]:
        sim = self.simulation_repo.get_simulation(simulation_id)
        if sim is None:
            raise SimulationNotFoundError(f"Simulation '{simulation_id}' not found.")
        return sim

    def get_simulation_logs(self, simulation_id: str) -> list[dict[str, Any]]:
        logs = self.simulation_repo.get_simulation_logs(simulation_id)
        if logs is None:
            raise SimulationNotFoundError(f"Simulation '{simulation_id}' not found.")
        return logs

    def list_history(self, event_id: Optional[str] = None) -> list[dict[str, Any]]:
        sims = self.simulation_repo.get_simulation_history(event_id=event_id)
        history: list[dict[str, Any]] = []
        for sim in sims:
            ev = self.event_repo.get_event_by_id(sim["event_id"])
            rec = self.recovery_repo.get_recovery_plan(sim["simulation_id"])
            after_score = None
            rec_status = "Pending"
            strategy = "Not generated"
            if rec:
                after_score = rec.get("comparison", {}).get("after", {}).get("impact_score")
                feasible_cand = next(
                    (c for c in rec.get("candidates", []) if c.get("is_feasible")),
                    None,
                )
                if feasible_cand:
                    rec_status = "Validated"
                    strategy = feasible_cand.get("title", "Validated plan")
                else:
                    rec_status = "Needs Review"
                    strategy = "No feasible recovery"
            history.append(
                {
                    "simulation_id": sim["simulation_id"],
                    "event_id": sim["event_id"],
                    "event_name": ev.get("name", "Configured Event") if ev else "Configured Event",
                    "scenario_label": sim.get("scenario", {}).get("label")
                    or sim.get("scenario", {}).get("type", "Failure"),
                    "severity": sim.get("severity_label", "Low"),
                    "impact_score_before": sim.get("impact_score", 0),
                    "impact_score_after": after_score,
                    "recovery_status": rec_status,
                    "recommended_strategy": strategy,
                    "executed_at": sim.get("created_at", ""),
                }
            )
        return history
