"""Seed demo events and baseline simulations using the active backend container."""

from app.api.dependencies import get_container


def main() -> None:
    container = get_container()
    events = container.event_service.list_events()
    sims = container.simulation_service.list_history()
    print(f"Seeded {len(events)} event(s) and {len(sims)} simulation(s).")


if __name__ == "__main__":
    main()
