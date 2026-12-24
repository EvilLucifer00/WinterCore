"""Run a fixed-arrival-rate load, stress, recovery, and soak test over local HTTP."""

import argparse
import asyncio
import json
import math
import platform
import subprocess
import tempfile
import time
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import httpx
from pydantic import ValidationError

from scripts.benchmark_recovery import (
    ATTENDEES,
    cases,
    check_result,
    ready,
    recovery_agent,
    request_recovery,
    seed,
)

MAX_IN_FLIGHT = 256
REQUEST_TIMEOUT = 5
MIN_CORRECT_RATE = 0.999
P95_TARGET_MS = 250

# The optional monitor interpreter supplies psutil without changing application dependencies.
MONITOR = """
import json, sys, time
import psutil

roots = json.loads(sys.argv[1])
previous = {}
last = time.monotonic()
while True:
    now = time.monotonic()
    metrics = {'at': time.time()}
    for service, pid in roots.items():
        processes = []
        try:
            root = psutil.Process(pid)
            processes = [root, *root.children(recursive=True)]
        except psutil.Error:
            pass
        resident = used = 0
        for process in processes:
            try:
                cpu = process.cpu_times()
                rss = process.memory_info().rss
                current = cpu.user + cpu.system
            except psutil.Error:
                continue
            previous_cpu = previous.get(process.pid, current)
            resident += rss
            used += max(0, current - previous_cpu)
            previous[process.pid] = current
        metrics[service] = {
            'rss_mib': round(resident / 1048576, 2),
            'cpu_core_pct': round(100 * used / max(now - last, 0.001), 2),
        }
    print(json.dumps(metrics), flush=True)
    last = now
    time.sleep(5)
"""


@contextmanager
def monitor(python, processes):
    samples = []
    if python is None:
        yield samples
        return
    subprocess.run([str(python), "-c", "import psutil"], check=True)
    with tempfile.TemporaryDirectory() as scratch:
        path = Path(scratch) / "telemetry.jsonl"
        with path.open("wb") as stream:
            process = subprocess.Popen(
                [str(python), "-u", "-c", MONITOR, json.dumps(processes)],
                stdout=stream,
            )
            try:
                yield samples
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=5)
        samples.extend(json.loads(line) for line in path.read_text().splitlines())


@dataclass
class Observation:
    offset: float
    status: str
    elapsed_ms: float
    dispatch_lag_ms: float


def percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    return round(ordered[math.ceil(len(ordered) * fraction) - 1], 2)


def summarize(records, duration):
    outcomes = Counter(record.status for record in records)
    successes = [record.elapsed_ms for record in records if record.status == "correct"]
    elapsed = [record.elapsed_ms for record in records]
    return {
        "scheduled": len(records),
        "correct": len(successes),
        "correct_rate": round(len(successes) / len(records), 6) if records else None,
        "correct_rps": round(len(successes) / duration, 2),
        "outcomes": dict(outcomes),
        "success_p50_ms": percentile(successes, 0.50),
        "success_p95_ms": percentile(successes, 0.95),
        "success_p99_ms": percentile(successes, 0.99),
        "all_outcomes_p95_ms": percentile(elapsed, 0.95),
        "dispatch_lag_p99_ms": percentile([record.dispatch_lag_ms for record in records], 0.99),
    }


async def stage(agent, workloads, executions, name, rps, seconds):
    async def check(index):
        case, attendees, payload = workloads[index % len(workloads)]
        result, _ = await request_recovery(agent, payload)
        check_result(result, case, attendees)
        assert result.execution_id not in executions
        executions.add(result.execution_id)

    return await measure_arrivals(check, name, rps, seconds)


async def measure_arrivals(
    check, name, rps, seconds, *, deadline=REQUEST_TIMEOUT, p95_target_ms=P95_TARGET_MS
):
    count = math.ceil(rps * seconds)
    if count < 1 or seconds <= 0:
        raise ValueError("Rate and duration must be positive")
    loop = asyncio.get_running_loop()
    pending = set()
    records = []
    peak_in_flight = 0

    async def send(index, due):
        dispatched = loop.time()
        offset = index / rps
        lag_ms = (dispatched - due) * 1000
        try:
            async with asyncio.timeout_at(due + deadline):
                await check(index)
                outcome = "correct"
        except TimeoutError:
            outcome = "deadline_exceeded"
        except httpx.HTTPStatusError as error:
            outcome = f"http_{error.response.status_code}"
        except httpx.RequestError as error:
            outcome = type(error).__name__
        except (AssertionError, ValidationError, AttributeError, KeyError, ValueError):
            outcome = "incorrect_response"
        records.append(Observation(offset, outcome, (loop.time() - due) * 1000, lag_ms))

    wall_start = time.time()
    started = loop.time()
    for index in range(count):
        due = started + index / rps
        await asyncio.sleep(max(0, due - loop.time()))
        lag = loop.time() - due
        if len(pending) >= MAX_IN_FLIGHT or lag >= deadline:
            reason = "in_flight_limit" if len(pending) >= MAX_IN_FLIGHT else "dispatch_expired"
            records.append(Observation(index / rps, reason, lag * 1000, lag * 1000))
            continue
        task = asyncio.create_task(send(index, due))
        pending.add(task)
        task.add_done_callback(pending.discard)
        peak_in_flight = max(peak_in_flight, len(pending))
    await asyncio.sleep(max(0, started + seconds - loop.time()))
    if pending:
        await asyncio.gather(*pending)
    actual_seconds = loop.time() - started
    assert len(records) == count
    summary = summarize(records, actual_seconds)
    summary["meets_target"] = (
        summary["correct_rate"] >= MIN_CORRECT_RATE
        and summary["all_outcomes_p95_ms"] <= p95_target_ms
    )
    summary.update(
        name=name,
        offered_rps=rps,
        offered_seconds=seconds,
        total_seconds=round(actual_seconds, 2),
        peak_in_flight=peak_in_flight,
        started_at_unix=wall_start,
        ended_at_unix=time.time(),
        windows=[
            {
                "start_second": offset,
                **summarize(
                    [record for record in records if offset <= record.offset < offset + 10],
                    min(10, seconds - offset),
                ),
            }
            for offset in range(0, seconds, 10)
        ],
    )
    print(
        f"{name}: offered {rps} req/s, correct {summary['correct']}/{summary['scheduled']}, "
        f"p95 {summary['all_outcomes_p95_ms']} ms, target {summary['meets_target']}",
        flush=True,
    )
    return summary


async def run(args):
    stages = []
    executions = set()
    with (
        recovery_agent(args.backend_python) as (agent_url, simulator, processes),
        simulator() as url,
    ):
        async with (
            httpx.AsyncClient(
                base_url=agent_url,
                trust_env=False,
                timeout=None,
                limits=httpx.Limits(
                    max_connections=MAX_IN_FLIGHT, max_keepalive_connections=MAX_IN_FLIGHT
                ),
            ) as agent,
            httpx.AsyncClient(base_url=url, trust_env=False, timeout=15) as backend,
        ):
            await ready(backend)
            health = await ready(agent)
            assert health["use_mock_model"] and not health["use_mock_backend"]
            workloads = []
            for attendees in ATTENDEES:
                case = cases(attendees)[0]
                workloads.append((case, attendees, await seed(backend, case, attendees)))
            with monitor(args.monitor_python, processes) as samples:
                warmup = await stage(agent, workloads, executions, "warmup", 10, args.stage_seconds)
                assert warmup["correct"] == warmup["scheduled"], warmup
                for name, rps in (
                    ("baseline", 20),
                    ("ramp_50", 50),
                    ("ramp_75", 75),
                    ("ramp_100", 100),
                    ("stress_150", 150),
                    ("stress_200", 200),
                    ("post_stress", 20),
                ):
                    stages.append(
                        await stage(agent, workloads, executions, name, rps, args.stage_seconds)
                    )
                steady_rates = [row["offered_rps"] for row in stages[:4] if row["meets_target"]]
                soak_rate = max(1, min(60, math.floor(0.75 * max(steady_rates, default=10))))
                stages.append(
                    await stage(agent, workloads, executions, "soak", soak_rate, args.soak_seconds)
                )
    return {
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "mode": "Local HTTP, deterministic planner, real in-memory simulator",
            "load_balancing": "One process per service, backend rate limiting disabled",
            "request_path": "POST /api/v1/recovery",
            "scenario": "Undersized venue rejected, feasible alternative validated and replayed",
            "event_sizes": ATTENDEES,
        },
        "target": {
            "minimum_correct_rate": MIN_CORRECT_RATE,
            "all_outcomes_p95_ms_at_most": P95_TARGET_MS,
            "request_deadline_seconds": REQUEST_TIMEOUT,
            "client_max_in_flight": MAX_IN_FLIGHT,
        },
        "warmup": warmup,
        "stages": stages,
        "process_samples": samples,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend-python", type=Path, required=True)
    parser.add_argument("--monitor-python", type=Path, help="Optional interpreter with psutil")
    parser.add_argument("--stage-seconds", type=int, default=20)
    parser.add_argument("--soak-seconds", type=int, default=180)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.stage_seconds <= 0 or args.soak_seconds <= 0:
        parser.error("Test durations must be positive")
    args.backend_python = args.backend_python.resolve()
    args.output.write_text(json.dumps(asyncio.run(run(args)), indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
