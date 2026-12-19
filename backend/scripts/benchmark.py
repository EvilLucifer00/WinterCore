"""Simple throughput benchmark for the standalone simulation engine."""

import time

from app.engine.graph.graph_builder import build_graph
from app.engine.simulation.simulator import run_simulation
from app.integrations.template_loader import TemplateLoader


def main(iterations: int = 100) -> None:
    event = TemplateLoader().load_sample_events()[0]
    graph = build_graph(event)
    start = time.perf_counter()
    for _ in range(iterations):
        run_simulation(
            event,
            {"type": "venue_unavailable", "target_node": "outdoor_venue", "severity": 95},
            graph=graph,
        )
    elapsed = time.perf_counter() - start
    print(f"{iterations} simulations completed in {elapsed:.3f}s ({iterations / elapsed:.1f} sims/sec)")


if __name__ == "__main__":
    main()
