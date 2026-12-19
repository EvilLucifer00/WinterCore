"""Shared pytest fixtures for unit and integration tests."""

import json
from pathlib import Path

import pytest

from app.api.dependencies import build_container

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_event() -> dict:
    return json.loads((FIXTURES_DIR / "sample_event.json").read_text(encoding="utf-8"))


@pytest.fixture
def sample_graph() -> dict:
    return json.loads((FIXTURES_DIR / "sample_graph.json").read_text(encoding="utf-8"))


@pytest.fixture
def sample_failure() -> dict:
    return json.loads((FIXTURES_DIR / "sample_failure.json").read_text(encoding="utf-8"))


@pytest.fixture
def sample_recovery() -> dict:
    return json.loads((FIXTURES_DIR / "sample_recovery.json").read_text(encoding="utf-8"))


@pytest.fixture
def fresh_container():
    return build_container(seed=True)
