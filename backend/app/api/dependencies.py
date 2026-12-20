"""Dependency injection container wiring repositories, engine, and services."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from app.core.config import get_settings
from app.core.workspace import PUBLIC_WORKSPACE_ID
from app.integrations.agent_client import AgentClient
from app.integrations.template_loader import TemplateLoader
from app.repositories.event_repository import EventRepository
from app.repositories.graph_repository import GraphRepository
from app.repositories.recovery_repository import RecoveryRepository
from app.repositories.simulation_repository import SimulationRepository
from app.services.event_service import EventService
from app.services.graph_service import GraphService
from app.services.recovery_service import RecoveryService
from app.services.report_service import ReportService
from app.services.scenario_service import ScenarioService
from app.services.simulation_service import SimulationService
from app.services.template_service import TemplateService


@dataclass
class ServiceContainer:
    template_loader: TemplateLoader
    event_repo: EventRepository
    graph_repo: GraphRepository
    simulation_repo: SimulationRepository
    recovery_repo: RecoveryRepository
    template_service: TemplateService
    event_service: EventService
    graph_service: GraphService
    scenario_service: ScenarioService
    simulation_service: SimulationService
    recovery_service: RecoveryService
    report_service: ReportService


def build_container(seed: bool = True) -> ServiceContainer:
    """Create a fresh service container (optionally seeded with demo events & baseline simulation)."""
    template_loader = TemplateLoader()
    event_repo = EventRepository()
    graph_repo = GraphRepository()
    simulation_repo = SimulationRepository()
    recovery_repo = RecoveryRepository()

    template_service = TemplateService(loader=template_loader)
    event_service = EventService(event_repo=event_repo, graph_repo=graph_repo)
    graph_service = GraphService(
        event_repo=event_repo,
        graph_repo=graph_repo,
        template_loader=template_loader,
    )
    scenario_service = ScenarioService(
        event_repo=event_repo,
        graph_service=graph_service,
        template_loader=template_loader,
    )
    simulation_service = SimulationService(
        event_repo=event_repo,
        graph_service=graph_service,
        scenario_service=scenario_service,
        simulation_repo=simulation_repo,
        recovery_repo=recovery_repo,
    )
    recovery_service = RecoveryService(
        event_repo=event_repo,
        graph_service=graph_service,
        simulation_repo=simulation_repo,
        recovery_repo=recovery_repo,
        agent_client=AgentClient(),
    )
    report_service = ReportService(
        event_repo=event_repo,
        graph_service=graph_service,
        simulation_repo=simulation_repo,
        recovery_repo=recovery_repo,
        recovery_service=recovery_service,
    )

    container = ServiceContainer(
        template_loader=template_loader,
        event_repo=event_repo,
        graph_repo=graph_repo,
        simulation_repo=simulation_repo,
        recovery_repo=recovery_repo,
        template_service=template_service,
        event_service=event_service,
        graph_service=graph_service,
        scenario_service=scenario_service,
        simulation_service=simulation_service,
        recovery_service=recovery_service,
        report_service=report_service,
    )

    if seed:
        _seed_demo_data(container)

    return container


def _seed_demo_data(container: ServiceContainer) -> None:
    """Seed sample events and run real initial simulations on evt_001 so frontend demo routes work immediately."""
    sample_events = container.template_loader.load_sample_events()
    for ev in sample_events:
        seeded = dict(ev)
        seeded["owner_id"] = PUBLIC_WORKSPACE_ID
        container.event_repo.create_event(seeded)

    if container.event_repo.get_event_by_id("evt_001"):
        container.graph_service.generate_graph("evt_001")
        # Execute real engine simulation for default flagship demo ID 'sim_001'
        container.simulation_service.run_single_simulation(
            event_id="evt_001",
            scenario_payload={
                "type": "venue_unavailable",
                "label": "Outdoor Venue Unavailable",
                "target_node": "outdoor_venue",
                "severity": 95,
                "cause": "Municipal winter storm advisory closed the open-air ground 90 minutes prior to gates opening.",
            },
            simulation_id="sim_001",
        )


@lru_cache(maxsize=1)
def get_container() -> ServiceContainer:
    """Return process-wide singleton ServiceContainer."""
    settings = get_settings()
    return build_container(seed=settings.should_seed_demo_data)
