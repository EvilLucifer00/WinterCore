from app.schemas import FrozenSnapshot


def available_resources(snapshot: FrozenSnapshot, resource_type: str | None = None) -> list[dict]:
    """Return configured, available backups for graph nodes."""
    nodes = {node.id for node in snapshot.graph.nodes}
    return [
        resource.model_dump(mode="json")
        for resource in snapshot.resources
        if resource.available
        and resource.backup_for in nodes
        and (resource_type is None or resource.type == resource_type)
    ]
