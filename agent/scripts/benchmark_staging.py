"""Measure live-model recovery on a separately verified staging deployment."""

import argparse
import asyncio
import json
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from scripts.benchmark_load import MIN_CORRECT_RATE, measure_arrivals
from scripts.benchmark_recovery import ATTENDEES, cases, request_recovery, seed


def api_url(value):
    url = urlsplit(value)
    loopback = url.hostname in {"localhost", "127.0.0.1", "::1"}
    if (
        (url.scheme != "https" and not (loopback and url.scheme == "http"))
        or not url.hostname
        or url.username
        or url.password
        or url.query
        or url.fragment
        or url.path.rstrip("/") != "/api/v1"
    ):
        raise argparse.ArgumentTypeError("Use an HTTPS API base URL or a loopback SSH tunnel")
    return value.rstrip("/")


def check_live_result(result, case, attendees):
    assert result.recommended_plan is not None
    plan = result.recommended_plan
    (action,) = plan.actions
    assert action.resource_id == case.winner and action.allocated_attendees == attendees
    (chosen,) = (
        candidate
        for candidate in result.candidate_results
        if candidate.candidate_id == plan.candidate_id
    )
    assert chosen.validation and chosen.validation.is_feasible and chosen.replay
    replay = chosen.replay
    assert replay.snapshot_id == result.snapshot_id
    assert replay.replay_id == plan.replay_id
    assert result.impact_after == replay.impact_after < replay.impact_before == result.impact_before
    assert replay.metrics_after.affected_attendees == 0
    assert all(
        not candidate.replay or (candidate.validation and candidate.validation.is_feasible)
        for candidate in result.candidate_results
    )


async def run(args):
    results = {
        "path": "POST /api/v1/recovery",
        "event_sizes": ATTENDEES,
        "minimum_correct_rate": MIN_CORRECT_RATE,
        "p95_target_ms": args.p95_target_ms,
        "request_deadline_seconds": args.deadline,
        "stages": [],
    }
    async with (
        httpx.AsyncClient(base_url=args.staging_agent_url, trust_env=False, timeout=None) as agent,
        httpx.AsyncClient(
            base_url=args.staging_backend_url, trust_env=False, timeout=20
        ) as backend,
    ):
        agent_health = (await agent.get("health", timeout=15)).raise_for_status().json()
        backend_health = (await backend.get("health")).raise_for_status().json()
        if (
            agent_health.get("service") != "seasonforge-agent"
            or agent_health.get("use_mock_model") is not False
            or agent_health.get("use_mock_backend") is not False
            or backend_health.get("storage_backend") != "postgres"
        ):
            raise RuntimeError("Expected a live-model agent and its PostgreSQL staging backend")

        workloads = []
        for attendees in ATTENDEES:
            case = cases(attendees)[0]
            workloads.append((case, attendees, await seed(backend, case, attendees)))
        executions = set()

        async def check(index):
            case, attendees, payload = workloads[index % len(workloads)]
            result, _ = await request_recovery(agent, payload, model_mode="real")
            check_live_result(result, case, attendees)
            assert result.execution_id not in executions
            executions.add(result.execution_id)

        for rate in args.requests_per_minute:
            row = await measure_arrivals(
                check,
                f"live_{rate}_requests_per_minute",
                rate / 60,
                args.stage_seconds,
                deadline=args.deadline,
                p95_target_ms=args.p95_target_ms,
            )
            results["stages"].append(row)
            args.output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
            if not row["meets_target"]:
                break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staging-agent-url", type=api_url, required=True)
    parser.add_argument("--staging-backend-url", type=api_url, required=True)
    parser.add_argument("--requests-per-minute", type=int, nargs="+", required=True)
    parser.add_argument("--stage-seconds", type=int, required=True)
    parser.add_argument("--p95-target-ms", type=int, required=True)
    parser.add_argument("--deadline", type=int, default=75)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if min(*args.requests_per_minute, args.stage_seconds, args.p95_target_ms, args.deadline) < 1:
        parser.error("Request rates, duration, latency target, and deadline must be positive")
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
