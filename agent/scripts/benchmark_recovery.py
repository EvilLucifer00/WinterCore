"""Evaluate the recovery API and simulator over loopback HTTP with a deterministic planner."""

import argparse
import asyncio
import json
import math
import os
import platform
import socket
import statistics
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import httpx

from app.schemas import RecoveryResponse

ROOT = Path(__file__).resolve().parents[2]
ATTENDEES = (600, 3500, 5000)
BUDGET = 100_000
DEADLINE = 90


@dataclass(frozen=True)
class Case:
    name: str
    resources: tuple[dict, ...]
    winner: str | None = None
    violation: str | None = None
    objective: str = "minimize_disruption"
    unsupported: bool = False


def cases(attendees):
    def resource(name, capacity=attendees, cost=20_000, minutes=10, available=True):
        return {
            "id": name,
            "name": name,
            "type": "venue",
            "backup_for": "outdoor_venue",
            "capacity": capacity,
            "activation_cost_inr": cost,
            "activation_time_minutes": minutes,
            "available": available,
        }

    undersized = resource("undersized", capacity=attendees - 1)
    fast = resource("fast", cost=80_000, minutes=5)
    cheap = resource("cheap", cost=25_000, minutes=75)
    return (
        Case("reject_then_recover", (undersized, fast), "fast", "INSUFFICIENT_CAPACITY"),
        Case("exact_limits", (resource("exact", cost=BUDGET, minutes=DEADLINE),), "exact"),
        Case("capacity_over", (undersized,), violation="INSUFFICIENT_CAPACITY"),
        Case("budget_over", (resource("expensive", cost=BUDGET + 1),), violation="BUDGET_EXCEEDED"),
        Case("deadline_over", (resource("late", minutes=DEADLINE + 1),), violation="TIME_EXCEEDED"),
        Case("unavailable", (resource("closed", available=False),)),
        Case("no_backup", ()),
        Case("unsupported_failure", (fast,), unsupported=True),
        Case("rank_by_impact", (cheap, fast), "fast"),
        Case("rank_by_cost", (cheap, fast), "cheap", objective="minimize_cost"),
    )


def free_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


@contextmanager
def service(directory, python, settings, port, processes=None):
    with tempfile.TemporaryFile(mode="w+b") as logs:
        process = subprocess.Popen(
            [str(python), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
             "--port", str(port), "--no-access-log", "--log-level", "warning"],
            cwd=directory,
            env=os.environ | settings,
            stdout=logs,
            stderr=subprocess.STDOUT,
        )
        if processes is not None:
            processes[directory.name] = process.pid
        try:
            yield f"http://127.0.0.1:{port}/api/v1"
        except Exception:
            if process.poll() is not None:
                logs.seek(0)
                print(logs.read().decode(errors="replace"), file=sys.stderr)
            raise
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


async def ready(client):
    for _ in range(120):
        try:
            return (await client.get("health", timeout=1)).raise_for_status().json()
        except httpx.HTTPError:
            await asyncio.sleep(0.25)
    raise RuntimeError(f"Service did not become ready at {client.base_url}")


async def seed(backend, case, attendees):
    template = ROOT / "backend" / "tests" / "fixtures" / "sample_event.json"
    event = json.loads(template.read_bytes())
    event.pop("id")
    event.update(
        name=f"Recovery benchmark {attendees} {case.name}",
        expected_attendees=attendees,
        emergency_budget_inr=BUDGET,
        time_until_event_minutes=DEADLINE,
        resources=case.resources,
    )
    for arrangement in event["arrangements"]:
        for key, value in arrangement["attributes"].items():
            if value == 5000:
                arrangement["attributes"][key] = attendees
    created = (await backend.post("events", json=event)).raise_for_status().json()
    scenario = (
        {"type": "vendor_cancellation", "target_node": "food_vendor", "severity": 95}
        if case.unsupported
        else {"type": "venue_unavailable", "target_node": "outdoor_venue", "severity": 95}
    )
    simulation = (
        await backend.post("simulations", json={"event_id": created["id"], "scenario": scenario})
    ).raise_for_status().json()
    return {
        key: simulation[key] for key in ("event_id", "simulation_id", "snapshot_id")
    } | {"objective": case.objective}


async def request_recovery(agent, payload, *, model_mode="mock"):
    request_id = uuid4().hex
    started = perf_counter()
    response = await agent.post("recovery", json=payload, headers={"X-Request-ID": request_id})
    elapsed_ms = (perf_counter() - started) * 1000
    response.raise_for_status()
    assert response.headers["X-Request-ID"] == request_id
    result = RecoveryResponse.model_validate_json(response.content)
    assert (result.event_id, result.simulation_id, result.snapshot_id) == (
        payload["event_id"], payload["simulation_id"], payload["snapshot_id"]
    )
    assert (result.data_mode, result.model_mode) == ("real", model_mode)
    return result, elapsed_ms


def check_result(result, case, attendees):
    plan = result.recommended_plan
    assert bool(plan) == bool(case.winner), result.model_dump()
    replayed = []
    rejected = []
    for candidate in result.candidate_results:
        assert candidate.validation.snapshot_id == result.snapshot_id
        if not candidate.validation.is_feasible:
            assert candidate.replay is None
            rejected.extend(violation.type for violation in candidate.violations)
            continue
        evidence = candidate.replay
        assert evidence is not None
        assert evidence.snapshot_id == result.snapshot_id
        assert evidence.impact_before == result.impact_before
        assert evidence.cost_inr <= BUDGET and evidence.activation_time_minutes <= DEADLINE
        action, = candidate.candidate.actions
        assert action.allocated_attendees == attendees
        replayed.append((action.resource_id, evidence))
    assert rejected == ([case.violation] if case.violation else []), rejected
    if case.unsupported:
        assert result.termination_reason == "unsupported_actions" and not result.candidate_results
    if not plan:
        assert result.status == "no_feasible_plan" and result.impact_after is None
    else:
        assert plan.actions[0].resource_id == case.winner
        assert result.impact_after < result.impact_before
        evidence = dict(replayed)[case.winner]
        assert plan.replay_id == evidence.replay_id and result.impact_after == evidence.impact_after
        assert evidence.metrics_after.affected_attendees == 0
    if case.name.startswith("rank_"):
        metrics = dict(replayed)
        assert metrics["fast"].impact_after < metrics["cheap"].impact_after
        assert metrics["fast"].cost_inr > metrics["cheap"].cost_inr
    return {
        "scenario": case.name,
        "attendees": attendees,
        "status": result.status,
        "reason": result.termination_reason,
        "impact_before": result.impact_before,
        "impact_after": result.impact_after,
        "selected": case.winner,
        "cost_inr": plan.estimated_cost_inr if plan else None,
        "activation_minutes": plan.activation_time_minutes if plan else None,
        "replayed_candidates": len(replayed),
        "violations": rejected,
        "preventive_recommendations": len(result.preventive_recommendations),
        "replay_metrics": (
            dict(replayed)[case.winner].metrics_after.model_dump() if plan else None
        ),
    }


async def error_case(agent, payload, status, code=None):
    response = await agent.post("recovery", json=payload)
    assert response.status_code == status, response.text
    if code:
        assert response.json()["error"]["code"] == code
    return {"status": status, "code": code}


async def load(agent, workloads, count, concurrency):
    gate = asyncio.Semaphore(concurrency)

    async def one(i):
        case, attendees, payload = workloads[i % len(workloads)]
        async with gate:
            result, duration = await request_recovery(agent, payload)
        check_result(result, case, attendees)
        return result.execution_id, duration

    started = perf_counter()
    records = await asyncio.gather(*(one(i) for i in range(count)), return_exceptions=True)
    total_seconds = perf_counter() - started
    successes = [record for record in records if not isinstance(record, BaseException)]
    errors = [str(record) for record in records if isinstance(record, BaseException)]
    durations = sorted(record[1] for record in successes)
    assert successes and len({record[0] for record in successes}) == len(successes)
    return {
        "requests": count,
        "max_in_flight": concurrency,
        "passed": len(successes),
        "p50_ms": round(statistics.median(durations), 2),
        "p95_ms": round(durations[math.ceil(len(durations) * 0.95) - 1], 2),
        "requests_per_second": round(count / total_seconds, 2),
        "errors": errors[:5],
    }


async def benchmark(backend, agent, count):
    await ready(backend)
    health = await ready(agent)
    assert health["use_mock_model"] and not health["use_mock_backend"], health
    rows, workloads = [], []
    for attendees in ATTENDEES:
        for case in cases(attendees):
            payload = await seed(backend, case, attendees)
            path = f"simulations/{payload['simulation_id']}"
            before = (await backend.get(f"{path}/snapshot")).raise_for_status().json()
            result, _ = await request_recovery(agent, payload)
            rows.append(check_result(result, case, attendees))
            after = (await backend.get(f"{path}/snapshot")).raise_for_status().json()
            assert before == after
            if case.name == "reject_then_recover":
                dashboard = (await backend.post(f"{path}/recovery")).raise_for_status().json()
                assert dashboard["comparison"]["after"]["impact_score"] == result.impact_after
                assert dashboard["comparison"]["after"]["affected_attendees"] == 0
                assert dashboard["termination_reason"] == result.termination_reason
                assert dashboard["recommended_plan_id"] == result.recommended_plan.candidate_id
                assert any(step["tool"] == "simulate_recovery" for step in dashboard["agent_activity"])
                workloads.append((case, attendees, payload))
    _, _, sample = workloads[0]
    errors = {
        "invalid_objective": await error_case(agent, sample | {"objective": "invalid"}, 422),
        "missing_simulation": await error_case(
            agent, sample | {"simulation_id": "missing"}, 404, "simulation_not_found"
        ),
        "wrong_snapshot": await error_case(
            agent, sample | {"snapshot_id": "wrong"}, 409, "snapshot_mismatch"
        ),
    }
    await load(agent, workloads, 30, 5)
    profiles = [await load(agent, workloads, count, parallel) for parallel in (1, 10, 25)]
    return rows, errors, profiles, sample


@contextmanager
def recovery_agent(backend_python):
    backend_settings = {
        "ENVIRONMENT": "development",
        "STORAGE_BACKEND": "memory",
        "REDIS_URL": "",
        "RATE_LIMIT_ENABLED": "false",
        "AGENT_ENABLED": "true",
        "AGENT_TIMEOUT_SECONDS": "10",
        "LOG_LEVEL": "WARNING",
    }
    agent_port, backend_port = free_port(), free_port()
    agent_settings = {
        "APP_ENV": "development",
        "USE_MOCK_MODEL": "true",
        "USE_MOCK_BACKEND": "false",
        "ENABLE_OPTIMIZER": "false",
        "BACKEND_BASE_URL": f"http://127.0.0.1:{backend_port}/api/v1",
        "MAX_PLAN_ATTEMPTS": "3",
        "MAX_TOOL_CALLS": "12",
        "MAX_MODEL_CALLS": "12",
        "MAX_ACTIONS_PER_PLAN": "5",
        "AGENT_TIMEOUT_SECONDS": "10",
        "BACKEND_TIMEOUT_SECONDS": "2",
        "LOG_LEVEL": "WARNING",
    }
    processes = {}
    with service(ROOT / "agent", sys.executable, agent_settings, agent_port, processes) as agent_url:
        backend_settings["AGENT_BASE_URL"] = agent_url.removesuffix("/api/v1")

        @contextmanager
        def backend_service():
            with service(
                ROOT / "backend", backend_python, backend_settings, backend_port, processes
            ) as backend_url:
                yield backend_url

        yield agent_url, backend_service, processes


async def run(args):
    with recovery_agent(args.backend_python) as (agent_url, backend_service, _):
        async with httpx.AsyncClient(base_url=agent_url, trust_env=False, timeout=15) as agent:
            with backend_service() as url:
                async with httpx.AsyncClient(base_url=url, trust_env=False, timeout=15) as backend:
                    rows, errors, profiles, sample = await benchmark(backend, agent, args.requests)
            errors["backend_stopped"] = await error_case(agent, sample, 503, "backend_unavailable")
    return {
        "environment": {
            "os": platform.platform(),
            "python": platform.python_version(),
            "logical_cpus": os.cpu_count(),
            "mode": "Two local HTTP services, deterministic planner, in-memory simulator",
        },
        "scenarios": rows,
        "dashboard_checks_passed": 3,
        "api_error_cases": errors,
        "load": profiles,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend-python", type=Path, default=Path(sys.executable))
    parser.add_argument("--requests", type=int, default=200, help="Requests per load profile")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.requests < 25:
        parser.error("--requests must be at least 25")
    args.backend_python = args.backend_python.resolve()
    result = asyncio.run(run(args))
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["load"], indent=2))
    if any(profile["passed"] != profile["requests"] for profile in result["load"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
