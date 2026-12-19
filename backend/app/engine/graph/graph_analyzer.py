"""Graph analysis algorithms: BFS, DFS, topological sort, reachability, centrality, cycles."""

from __future__ import annotations

from collections import deque
from typing import Any

from app.engine.graph.graph_builder import MultiDiGraph


def bfs_downstream(graph: MultiDiGraph, start_node: str) -> list[tuple[str, int]]:
    """Return downstream (node_id, depth) pairs discovered from start_node via BFS."""
    if not graph.has_node(start_node):
        return []

    visited: set[str] = {start_node}
    queue: deque[tuple[str, int]] = deque([(start_node, 0)])
    discovered: list[tuple[str, int]] = []

    while queue:
        current, depth = queue.popleft()
        for _, target in graph.out_edges(current):
            if target not in visited:
                visited.add(target)
                discovered.append((target, depth + 1))
                queue.append((target, depth + 1))
    return discovered


def dfs_explore(graph: MultiDiGraph, start_node: str) -> list[str]:
    """Return downstream node IDs reachable from start_node via DFS pre-order."""
    if not graph.has_node(start_node):
        return []

    visited: set[str] = set()
    order: list[str] = []

    def _visit(node_id: str) -> None:
        visited.add(node_id)
        order.append(node_id)
        for _, target in graph.out_edges(node_id):
            if target not in visited:
                _visit(target)

    _visit(start_node)
    return order


def get_reachable_nodes(graph: MultiDiGraph, start_node: str) -> set[str]:
    """Return set of all downstream nodes reachable from start_node (excluding itself)."""
    return {node_id for node_id, _ in bfs_downstream(graph, start_node)}


def find_cycles(graph: MultiDiGraph) -> list[list[str]]:
    """Detect directed cycles (including self-loops) and return cycle paths."""
    cycles: list[list[str]] = []
    seen_signatures: set[tuple[str, ...]] = set()
    state: dict[str, int] = {}  # 0 unvisited, 1 visiting, 2 done
    stack: list[str] = []

    def _dfs(node_id: str) -> None:
        state[node_id] = 1
        stack.append(node_id)
        for _, target in graph.out_edges(node_id):
            tgt_state = state.get(target, 0)
            if tgt_state == 1:
                idx = stack.index(target)
                cycle = stack[idx:] + [target]
                core = cycle[:-1]
                # Canonical signature rotated to smallest node ID
                min_idx = core.index(min(core))
                sig = tuple(core[min_idx:] + core[:min_idx])
                if sig not in seen_signatures:
                    seen_signatures.add(sig)
                    cycles.append(cycle)
            elif tgt_state == 0:
                _dfs(target)
        stack.pop()
        state[node_id] = 2

    for node_id in graph.nodes():
        if state.get(node_id, 0) == 0:
            _dfs(node_id)
    return cycles


def topological_sort_nodes(graph: MultiDiGraph) -> list[str]:
    """Return topological ordering using Kahn's algorithm. Raises ValueError if cyclic."""
    in_degree: dict[str, int] = {nid: 0 for nid in graph.nodes()}
    adjacency: dict[str, list[str]] = {nid: [] for nid in graph.nodes()}

    seen_edges: set[tuple[str, str]] = set()
    for u, v in graph.edges():
        if u not in adjacency or v not in in_degree:
            continue
        if (u, v) in seen_edges:
            continue
        seen_edges.add((u, v))
        adjacency[u].append(v)
        in_degree[v] += 1

    queue: deque[str] = deque(sorted(nid for nid, deg in in_degree.items() if deg == 0))
    order: list[str] = []

    while queue:
        current = queue.popleft()
        order.append(current)
        for nxt in sorted(adjacency[current]):
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    if len(order) != len(in_degree):
        raise ValueError("Graph contains circular dependencies and cannot be topologically sorted.")
    return order


def calculate_centrality(graph: MultiDiGraph) -> dict[str, dict[str, Any]]:
    """Compute downstream reachability and out-degree centrality for every node."""
    total_nodes = max(1, graph.number_of_nodes() - 1)
    scores: dict[str, dict[str, Any]] = {}
    for node_id in graph.nodes():
        reachable = get_reachable_nodes(graph, node_id)
        out_deg = graph.out_degree(node_id)
        in_deg = graph.in_degree(node_id)
        scores[node_id] = {
            "in_degree": in_deg,
            "out_degree": out_deg,
            "dependent_count": len(reachable),
            "reachability_ratio": round(len(reachable) / total_nodes, 3),
        }
    return scores
