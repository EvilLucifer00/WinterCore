"""BFS-driven cascading failure propagation with dependency rule evaluation."""

from __future__ import annotations

from collections import deque
from typing import Any, Optional

from app.engine.graph.dependency_resolver import evaluate_node_dependencies
from app.engine.graph.graph_builder import MultiDiGraph
from app.engine.simulation.event_logger import SimulationEventLogger
from app.engine.simulation.state import SimulationState
from app.utils.enums import NodeStatus


def get_direct_dependencies(graph: MultiDiGraph, node_id: str) -> list[str]:
    """Return unique direct downstream neighbor IDs of node_id."""
    seen: list[str] = []
    for _, target in graph.out_edges(node_id):
        if target not in seen:
            seen.append(target)
    return seen


def get_indirect_dependencies(graph: MultiDiGraph, node_id: str) -> list[str]:
    """Return unique downstream nodes at depth >= 2 from node_id."""
    direct = set(get_direct_dependencies(graph, node_id))
    visited = {node_id} | direct
    queue: deque[str] = deque(direct)
    indirect: list[str] = []

    while queue:
        current = queue.popleft()
        for _, target in graph.out_edges(current):
            if target not in visited:
                visited.add(target)
                indirect.append(target)
                queue.append(target)
    return indirect


def generate_failure_path(graph: MultiDiGraph, root_node_id: str) -> list[list[str]]:
    """Return all simple directed paths starting from root_node_id (capped for safety)."""
    if not graph.has_node(root_node_id):
        return []

    paths: list[list[str]] = []
    max_paths = 32

    def _dfs(current: str, path: list[str]) -> None:
        if len(paths) >= max_paths:
            return
        neighbors = get_direct_dependencies(graph, current)
        unvisited = [n for n in neighbors if n not in path]
        if not unvisited:
            paths.append(list(path))
            return
        for nxt in unvisited:
            path.append(nxt)
            _dfs(nxt, path)
            path.pop()

    _dfs(root_node_id, [root_node_id])
    return paths


def evaluate_dependency(
    graph: MultiDiGraph,
    node_id: str,
    state: SimulationState,
) -> tuple[NodeStatus, list[str], list[str]]:
    """Evaluate a single node's incoming dependency conditions against state."""
    return evaluate_node_dependencies(graph, node_id, state)


def propagate_failure(
    graph: MultiDiGraph,
    state: SimulationState,
    failed_node_id: str,
    logger: Optional[SimulationEventLogger] = None,
) -> dict[str, Any]:
    """Propagate a failure downstream from failed_node_id via BFS + rule evaluation.

    Critical rule: BFS identifies *potentially* affected downstream nodes, while
    the dependency resolver decides whether each node actually degrades/blocks
    (e.g. a backup-covered power source does NOT disable sound/lighting).
    """
    if not graph.has_node(failed_node_id):
        return {
            "directly_affected": [],
            "indirectly_affected": [],
            "affected_edge_ids": [],
            "failure_paths": [],
        }

    directly_affected: list[str] = []
    indirectly_affected: list[str] = []
    affected_edge_ids: list[str] = []
    affected_edge_set: set[str] = set()

    root_state = state.get_node(failed_node_id)
    if root_state is None or root_state.status in (
        NodeStatus.HEALTHY.value,
        NodeStatus.RECOVERING.value,
    ):
        # Backup absorbed the root failure; no downstream disruption propagates
        return {
            "directly_affected": [],
            "indirectly_affected": [],
            "affected_edge_ids": [],
            "failure_paths": [[failed_node_id]],
        }

    visited_depth: dict[str, int] = {failed_node_id: 0}
    queue: deque[tuple[str, int]] = deque([(failed_node_id, 0)])
    logged_nodes: set[str] = {failed_node_id}

    while queue:
        current_id, depth = queue.popleft()
        current_node = state.get_node(current_id)
        if current_node is None:
            continue

        for _, target_id, edge_key, edge_data in graph.out_edges(
            current_id, keys=True, data=True
        ):
            edge_id = str(edge_data.get("id", edge_key))
            next_depth = depth + 1

            target_node = state.get_node(target_id)
            if target_node is None:
                continue

            previous_status = target_node.status
            evaluated_status, reasons, trigger_edges = evaluate_node_dependencies(
                graph, target_id, state
            )

            # Propagate delay downstream proportionally
            if current_node.delay_minutes > 0 and evaluated_status != NodeStatus.HEALTHY.value:
                target_node.delay_minutes = max(
                    target_node.delay_minutes,
                    round(current_node.delay_minutes * (1.0 if edge_data.get("required", True) else 0.5)),
                )

            if evaluated_status != NodeStatus.HEALTHY.value:
                if edge_id not in affected_edge_set:
                    affected_edge_set.add(edge_id)
                    affected_edge_ids.append(edge_id)
                for te in trigger_edges:
                    if te not in affected_edge_set:
                        affected_edge_set.add(te)
                        affected_edge_ids.append(te)

                target_node.mark_status(
                    evaluated_status,
                    reasons[0] if reasons else f"Dependency '{current_id}' disrupted",
                )

                if target_id not in logged_nodes:
                    logged_nodes.add(target_id)
                    if next_depth == 1:
                        directly_affected.append(target_id)
                    else:
                        indirectly_affected.append(target_id)

                    if logger:
                        logger.log(
                            phase="direct" if next_depth == 1 else "indirect",
                            node_id=target_id,
                            status=target_node.status,
                            edge_ids=sorted(set([edge_id] + trigger_edges)),
                            event_type="DEPENDENCY_FAILED"
                            if target_node.status == NodeStatus.BLOCKED.value
                            else "DEPENDENCY_DEGRADED",
                            cause=current_id,
                            previous_status=previous_status,
                            current_status=target_node.status,
                            message=(
                                f"{target_node.label} {target_node.status} — "
                                f"{reasons[0] if reasons else f'impacted by {current_node.label}'}"
                            ),
                        )

                if target_id not in visited_depth:
                    visited_depth[target_id] = next_depth
                    queue.append((target_id, next_depth))

    state.affected_edge_ids = affected_edge_ids
    failure_paths = generate_failure_path(graph, failed_node_id)

    # Filter failure paths to edges/nodes that actually experienced disruption
    disrupted_nodes = {failed_node_id} | set(directly_affected) | set(indirectly_affected)
    active_paths = []
    for path in failure_paths:
        truncated: list[str] = []
        for nid in path:
            if nid in disrupted_nodes:
                truncated.append(nid)
            else:
                break
        if truncated and truncated not in active_paths:
            active_paths.append(truncated)

    return {
        "directly_affected": directly_affected,
        "indirectly_affected": indirectly_affected,
        "affected_edge_ids": affected_edge_ids,
        "failure_paths": active_paths or [[failed_node_id]],
    }
