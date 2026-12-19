import asyncio
from pathlib import Path

import httpx
import pytest

from app.backend import HTTPBackend, MockBackend, load_context
from app.errors import BackendContractError, SnapshotMismatch
from app.inspection import available_resources
from app.schemas import ChangeVenue, PlanRequest, RecoveryRequest

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_capacity_and_replay():
    async def run():
        backend = MockBackend()
        request = RecoveryRequest(
            event_id="evt_concert_001", simulation_id="sim_001", snapshot_id="snap_001"
        )
        snapshot = await load_context(backend, request)
        assert len(available_resources(snapshot, "venue")) == 2
        action = ChangeVenue(
            type="CHANGE_VENUE",
            target="outdoor_venue",
            resource_id="indoor_backup_a",
            allocated_attendees=5000,
        )
        plan = PlanRequest(snapshot_id="snap_001", actions=[action])
        result = await backend.validate_plan("sim_001", plan)
        assert not result.is_feasible
        assert result.violations[0].shortage == 2000
        action = action.model_copy(update={"resource_id": "indoor_backup_b"})
        plan = PlanRequest(snapshot_id="snap_001", actions=[action])
        first = await backend.replay("sim_001", plan)
        second = await backend.replay("sim_001", plan)
        assert first.replay_id != second.replay_id
        assert await load_context(backend, request) == snapshot
        with pytest.raises(SnapshotMismatch):
            await load_context(backend, request.model_copy(update={"event_id": "other"}))

    asyncio.run(run())


def test_http_client_path_headers_and_contract():
    async def run():
        def transport(req):
            assert req.url.raw_path == b"/api/v1/simulations/a%20b/snapshot"
            assert req.headers["X-Request-ID"] == "req"
            assert req.headers["X-Execution-ID"] == "exec"
            return httpx.Response(200, json={})

        async with httpx.AsyncClient(
            base_url="http://backend/api/v1", transport=httpx.MockTransport(transport)
        ) as client:
            with pytest.raises(BackendContractError):
                await HTTPBackend(client, "exec", "req", 1).get_snapshot("a b")

    asyncio.run(run())
