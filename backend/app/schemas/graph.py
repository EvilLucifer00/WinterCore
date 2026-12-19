"""Dependency graph schemas matching frontend React Flow adapter and engine."""

from typing import Any, Optional

from pydantic import Field

from app.schemas.common import APIBaseModel


class GraphNode(APIBaseModel):
    id: str
    label: str
    type: str = "arrangement"
    status: str = "healthy"
    priority: str = "medium"
    attributes: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(APIBaseModel):
    id: str
    source: str
    target: str
    type: str = "all_required"
    required: bool = True
    condition: Optional[str] = None
    min_capacity: Optional[float] = None
    deadline_minutes: Optional[float] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class DependencyGraph(APIBaseModel):
    event_id: str
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


class GraphValidationResult(APIBaseModel):
    valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    cycles: list[list[str]] = Field(default_factory=list)
    isolated_nodes: list[str] = Field(default_factory=list)
    missing_dependencies: list[dict[str, Any]] = Field(default_factory=list)
    topological_order: list[str] = Field(default_factory=list)
