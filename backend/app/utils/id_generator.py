"""Deterministic and unique ID generation utilities."""

import uuid


def generate_id(prefix: str) -> str:
    """Return a short prefixed unique identifier (e.g. 'evt_a1b2c3d4')."""
    token = uuid.uuid4().hex[:8]
    return f"{prefix}_{token}"
