"""Build and mutate NetworkX MultiDiGraph dependency graphs."""

from __future__ import annotations

import copy
from typing import Any, Iterable, Iterator, Optional

try:
    import networkx as nx

    MultiDiGraph = nx.MultiDiGraph
    USING_NETWORKX = True
except ImportError:  # pragma: no cover - lightweight fallback when networkx isn't installed
    USING_NETWORKX = False

    class _NodeView:
        def __init__(self, nodes: dict[str, dict[str, Any]]) -> None:
            self._nodes = nodes

        def __call__(self, data: bool = False) -> Iterator[Any]:
            if data:
                return iter((k, v) for k, v in self._nodes.items())
            return iter(self._nodes.keys())

        def __getitem__(self, node_id: str) -> dict[str, Any]:
            return self._nodes[node_id]

        def __contains__(self, node_id: object) -> bool:
            return node_id in self._nodes

        def __iter__(self) -> Iterator[str]:
            return iter(self._nodes.keys())

        def __len__(self) -> int:
            return len(self._nodes)

        def get(self, node_id: str, default: Any = None) -> Any:
            return self._nodes.get(node_id, default)

    class _EdgeView:
        def __init__(self, edges: list[tuple[str, str, str, dict[str, Any]]]) -> None:
            self._edges = edges

        def __call__(self, data: bool = False, keys: bool = False) -> Iterator[Any]:
            for u, v, k, d in self._edges:
                if keys and data:
                    yield (u, v, k, d)
                elif keys:
                    yield (u, v, k)
                elif data:
                    yield (u, v, d)
                else:
                    yield (u, v)

        def __iter__(self) -> Iterator[tuple[str, str]]:
            for u, v, _, _ in self._edges:
                yield (u, v)

        def __len__(self) -> int:
            return len(self._edges)

    class MultiDiGraph:  # type: ignore[no-redef]
        """Minimal NetworkX MultiDiGraph-compatible fallback for bare environments."""

        def __init__(self, **attrs: Any) -> None:
            self.graph: dict[str, Any] = dict(attrs)
            self._nodes: dict[str, dict[str, Any]] = {}
            self._edges: list[tuple[str, str, str, dict[str, Any]]] = []
            self.nodes = _NodeView(self._nodes)
            self.edges = _EdgeView(self._edges)

        def add_node(self, node_id: str, **attrs: Any) -> None:
            if node_id in self._nodes:
                self._nodes[node_id].update(attrs)
            else:
                self._nodes[node_id] = dict(attrs)

        def has_node(self, node_id: str) -> bool:
            return node_id in self._nodes

        def add_edge(self, u: str, v: str, key: Optional[str] = None, **attrs: Any) -> str:
            if u not in self._nodes:
                self._nodes[u] = {}
            if v not in self._nodes:
                self._nodes[v] = {}
            edge_key = key or attrs.get("id") or f"edge_{len(self._edges) + 1:03d}"
            self._edges.append((u, v, str(edge_key), dict(attrs)))
            return str(edge_key)

        def remove_edge(self, u: str, v: str, key: Optional[str] = None) -> None:
            for idx, (eu, ev, ek, _) in enumerate(self._edges):
                if eu == u and ev == v and (key is None or ek == key):
                    del self._edges[idx]
                    return
            raise KeyError(f"Edge ({u}, {v}, {key}) not found")

        def in_edges(self, node_id: str, keys: bool = False, data: bool = False) -> list[Any]:
            result = []
            for u, v, k, d in self._edges:
                if v == node_id:
                    if keys and data:
                        result.append((u, v, k, d))
                    elif keys:
                        result.append((u, v, k))
                    elif data:
                        result.append((u, v, d))
                    else:
                        result.append((u, v))
            return result

        def out_edges(self, node_id: str, keys: bool = False, data: bool = False) -> list[Any]:
            result = []
            for u, v, k, d in self._edges:
                if u == node_id:
                    if keys and data:
                        result.append((u, v, k, d))
                    elif keys:
                        result.append((u, v, k))
                    elif data:
                        result.append((u, v, d))
                    else:
                        result.append((u, v))
            return result

        def in_degree(self, node_id: str) -> int:
            return len(self.in_edges(node_id))

        def out_degree(self, node_id: str) -> int:
            return len(self.out_edges(node_id))

        def number_of_nodes(self) -> int:
            return len(self._nodes)

        def number_of_edges(self) -> int:
            return len(self._edges)

        def copy(self) -> "MultiDiGraph":
            clone = MultiDiGraph(**copy.deepcopy(self.graph))
            for nid, ndata in self._nodes.items():
                clone.add_node(nid, **copy.deepcopy(ndata))
            for u, v, k, d in self._edges:
                clone.add_edge(u, v, key=k, **copy.deepcopy(d))
            return clone


def _get_field(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def build_graph(
    event_config: Any,
    dependency_rules: Optional[Iterable[Any]] = None,
) -> MultiDiGraph:
    """Build a directed dependency MultiDiGraph from event configuration and rules."""
    event_id = _get_field(event_config, "id", "evt_unknown")
    graph = MultiDiGraph(event_id=event_id)

    arrangements = _get_field(event_config, "arrangements", []) or []
    seen_ids: list[str] = []
    duplicate_ids: list[str] = []
    node_id_set: set[str] = set()

    for arr in arrangements:
        node_id = _get_field(arr, "id")
        if not node_id:
            continue
        if node_id in node_id_set:
            duplicate_ids.append(node_id)
        else:
            node_id_set.add(node_id)
            seen_ids.append(node_id)
        add_arrangement(graph, arr)

    graph.graph["duplicate_node_ids"] = duplicate_ids
    graph.graph["missing_dependencies"] = []

    edge_counter = 1
    existing_pairs: set[tuple[str, str, str]] = set()

    def _register_edge(
        source: str,
        target: str,
        dep_type: str = "all_required",
        required: bool = True,
        edge_id: Optional[str] = None,
        extra: Optional[dict[str, Any]] = None,
    ) -> None:
        nonlocal edge_counter
        if source not in node_id_set or target not in node_id_set:
            graph.graph["missing_dependencies"].append(
                {
                    "edge_id": edge_id or f"edge_{edge_counter:03d}",
                    "source": source,
                    "target": target,
                    "type": dep_type,
                }
            )
            return
        sig = (source, target, dep_type)
        if sig in existing_pairs:
            return
        existing_pairs.add(sig)
        eid = edge_id or f"edge_{edge_counter:03d}"
        edge_counter += 1
        dep_payload = {
            "id": eid,
            "source": source,
            "target": target,
            "type": dep_type,
            "required": required,
            **(extra or {}),
        }
        add_dependency(graph, dep_payload)

    # 1. Arrangement-level depends_on declarations
    for arr in arrangements:
        target_id = _get_field(arr, "id")
        depends_on = _get_field(arr, "depends_on", []) or []
        for dep_id in depends_on:
            if not dep_id:
                continue
            _register_edge(
                source=dep_id,
                target=target_id,
                dep_type="all_required",
                required=True,
            )

    # 2. Explicit dependencies declared on the event
    explicit_deps = _get_field(event_config, "dependencies", []) or []
    for dep in explicit_deps:
        src = _get_field(dep, "source")
        tgt = _get_field(dep, "target")
        if not src or not tgt:
            continue
        dep_type = _get_field(dep, "type", "all_required")
        required = bool(_get_field(dep, "required", True))
        eid = _get_field(dep, "id")
        extra = {}
        for field_name in ("condition", "min_capacity", "deadline_minutes", "metadata"):
            val = _get_field(dep, field_name)
            if val is not None:
                extra[field_name] = val
        _register_edge(src, tgt, dep_type=dep_type, required=required, edge_id=eid, extra=extra)

    # 3. External dependency rules (e.g. from Member 4 occasion templates)
    if dependency_rules:
        for rule in dependency_rules:
            src = _get_field(rule, "source")
            tgt = _get_field(rule, "target")
            if not src or not tgt:
                continue
            # Template rules only attach when both nodes exist in the selected event
            if src in node_id_set and tgt in node_id_set:
                _register_edge(
                    source=src,
                    target=tgt,
                    dep_type=_get_field(rule, "type", "all_required"),
                    required=bool(_get_field(rule, "required", True)),
                    edge_id=_get_field(rule, "id"),
                    extra=_get_field(rule, "metadata") or {},
                )

    return graph


def add_arrangement(graph: MultiDiGraph, arrangement: Any) -> str:
    """Insert or update an arrangement node in the graph."""
    node_id = _get_field(arrangement, "id")
    label = (
        _get_field(arrangement, "name")
        or _get_field(arrangement, "label")
        or node_id
    )
    node_type = _get_field(arrangement, "type") or _get_field(arrangement, "category") or "arrangement"
    priority = _get_field(arrangement, "priority", "medium")
    available = bool(_get_field(arrangement, "available", True))
    attributes = copy.deepcopy(_get_field(arrangement, "attributes", {}) or {})
    status = _get_field(arrangement, "status", "healthy" if available else "inactive")
    category = _get_field(arrangement, "category", node_type)

    graph.add_node(
        node_id,
        id=node_id,
        label=label,
        type=node_type,
        category=category,
        status=status,
        priority=priority,
        available=available,
        attributes=attributes,
    )
    return node_id


def add_dependency(graph: MultiDiGraph, dependency: Any) -> str:
    """Insert a directed dependency edge between source -> target."""
    source = _get_field(dependency, "source")
    target = _get_field(dependency, "target")
    edge_id = _get_field(dependency, "id") or f"edge_{graph.number_of_edges() + 1:03d}"
    dep_type = _get_field(dependency, "type", "all_required")
    required = bool(_get_field(dependency, "required", True))
    condition = _get_field(dependency, "condition")
    min_capacity = _get_field(dependency, "min_capacity")
    deadline_minutes = _get_field(dependency, "deadline_minutes")
    metadata = copy.deepcopy(_get_field(dependency, "metadata", {}) or {})

    attrs: dict[str, Any] = {
        "id": edge_id,
        "source": source,
        "target": target,
        "type": dep_type,
        "required": required,
        "metadata": metadata,
    }
    if condition is not None:
        attrs["condition"] = condition
    if min_capacity is not None:
        attrs["min_capacity"] = min_capacity
    if deadline_minutes is not None:
        attrs["deadline_minutes"] = deadline_minutes

    graph.add_edge(source, target, key=edge_id, **attrs)
    return edge_id


def remove_dependency(graph: MultiDiGraph, edge_id: str) -> bool:
    """Remove an edge by its edge ID. Returns True if removed."""
    for u, v, k, data in list(graph.edges(keys=True, data=True)):
        if k == edge_id or data.get("id") == edge_id:
            graph.remove_edge(u, v, key=k)
            return True
    return False


def update_node_attributes(
    graph: MultiDiGraph,
    node_id: str,
    attributes: dict[str, Any],
) -> None:
    """Merge attributes into an existing graph node."""
    if not graph.has_node(node_id):
        raise KeyError(f"Node '{node_id}' does not exist in graph.")
    current = graph.nodes[node_id].setdefault("attributes", {})
    current.update(copy.deepcopy(attributes))
