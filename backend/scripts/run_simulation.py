"""Run a standalone simulation directly from the CLI without FastAPI."""

import json

from app.engine.graph.graph_builder import build_graph
from app.engine.simulation.simulator import run_simulation
from app.integrations.template_loader import TemplateLoader


def main() -> None:
    loader = TemplateLoader()
    event = loader.load_sample_events()[0]
    sample_graph = loader.load_sample_graph(event["id"])
    from app.engine.graph.graph_serializer import json_to_graph

    graph = json_to_graph(sample_graph) if sample_graph else build_graph(event)
    result, _ = run_simulation(
        event,
        {"type": "venue_unavailable", "target_node": "outdoor_venue", "severity": 95},
        graph=graph,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
