import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas import ChangeVenue, FrozenSnapshot, RecoveryRequest

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


@pytest.mark.parametrize(
    ("schema", "filename"),
    [
        (FrozenSnapshot, "concert_snapshot.json"),
        (RecoveryRequest, "recovery_request.json"),
    ],
)
def test_fixture_round_trip(schema, filename):
    raw = json.loads((FIXTURES / filename).read_text(encoding="utf-8-sig"))
    assert schema.model_validate(raw).model_dump(mode="json") == raw


@pytest.mark.parametrize(
    "change",
    [
        {"event_id": " "},
        {"objective": "fastest"},
        {"unexpected": 1},
    ],
)
def test_invalid_request(change):
    payload = {"event_id": "evt", "simulation_id": "sim", "snapshot_id": "snap"} | change
    with pytest.raises(ValidationError):
        RecoveryRequest.model_validate(payload)


@pytest.mark.parametrize("value", [0, -1, "5000", True])
def test_invalid_allocation(value):
    with pytest.raises(ValidationError):
        ChangeVenue(
            type="CHANGE_VENUE", target="venue", resource_id="backup", allocated_attendees=value
        )
