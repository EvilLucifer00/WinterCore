import asyncio
from collections import deque
from time import perf_counter

import httpx
import psutil

from utils.runtime import distribution, seconds_ms

ROUTES = ('health', 'templates')


class ServiceResources:
    def __init__(self, pid):
        self.root = psutil.Process(pid)
        self.processes = {}
        self.sample()

    def sample(self):
        # On Windows a venv launcher spawns the Python process running Uvicorn.
        tree = [self.root, *self.root.children(recursive=True)]
        self.processes = {item.pid: self.processes.get(item.pid, item) for item in tree}
        cpu = rss = 0
        for process in self.processes.values():
            try:
                cpu += process.cpu_percent()
                rss += process.memory_info().rss
            except psutil.NoSuchProcess:
                if process.pid == self.root.pid:
                    raise
        return cpu, rss / 1024**2, len(self.processes)


async def one_request(client, path, stage, active):
    start = perf_counter()
    row = {'suite': 'performance', 'stage': stage, 'route': path, 'in_flight_at_dispatch': active}
    try:
        async with asyncio.timeout(client.timeout.read):
            response = await client.get(path)
        row['status'] = response.status_code
        if response.status_code != 200:
            row['outcome'] = 'http_error'
        else:
            payload = response.json()
            valid = (isinstance(payload, list) and bool(payload) if path == 'templates' else
                     isinstance(payload, dict) and payload.get('status') == 'ok')
            row['outcome'] = 'success' if valid else 'invalid_response'
    except (TimeoutError, httpx.TimeoutException):
        row['outcome'] = 'timeout'
    except httpx.RequestError:
        row['outcome'] = 'transport_error'
    except ValueError:
        row['outcome'] = 'invalid_response'
    row['latency_ms'] = seconds_ms(start)
    return row


async def load(client, args, processes):
    samples, summaries, resource_samples = [], [], []
    recent = deque(maxlen=args.error_window)
    monitors = {name: ServiceResources(pid) for name, pid in processes.items()}
    next_resource = perf_counter() + 1
    stop_reason = None
    last_target = 0
    for index, users in enumerate(args.users, 1):
        if stop_reason:
            break
        started = perf_counter()
        active = set()
        peak = 0
        time_at_target = 0.0
        last_sample_at, last_pending = started, 0
        dispatch_at = started
        stage_rows = []
        launched = 0
        while True:
            now = perf_counter()
            if last_pending >= users:
                time_at_target += max(0, min(now, started + args.ramp + args.hold)
                                      - max(last_sample_at, started + args.ramp))
            last_sample_at = now
            for task in [task for task in active if task.done()]:
                active.remove(task)
                row = task.result()
                stage_rows.append(row)
                recent.append(row['outcome'] != 'success')
                if row.get('status') in {401, 403, 429}:
                    stop_reason = f'HTTP {row["status"]}'
            if len(recent) >= args.error_window and sum(recent) / len(recent) > args.max_error_rate:
                stop_reason = stop_reason or 'rolling error rate exceeded'
            if now >= next_resource:
                for name, process in monitors.items():
                    try:
                        cpu, rss, process_count = process.sample()
                    except psutil.NoSuchProcess:
                        stop_reason = stop_reason or f'{name} process disappeared'
                        continue
                    resource_samples.append({'suite': 'resource', 'stage': index, 'service': name,
                                             'processes_observed': process_count, 'cpu_pct_one_core': cpu,
                                             'rss_mib': round(rss, 3)})
                    if cpu > args.max_cpu_pct or rss > args.max_rss_mib:
                        stop_reason = stop_reason or f'{name} exceeded CPU or RSS ceiling'
                next_resource = now + 1
            if len(samples) + launched >= args.request_budget:
                stop_reason = stop_reason or 'request budget exhausted'
            elapsed = now - started
            if stop_reason or elapsed >= args.ramp + args.hold:
                break
            progress = min(elapsed / args.ramp, 1) if args.ramp else 1
            parallel = max(1, round(last_target + (users - last_target) * progress))
            if now >= dispatch_at and len(active) < parallel:
                slots = parallel - len(active) if args.profile == 'concurrent' else 1
                batch = min(slots, args.request_budget - len(samples) - launched)
                for _ in range(batch):
                    route = ROUTES[(len(samples) + launched) % len(ROUTES)]
                    task = asyncio.create_task(one_request(client, route, index, len(active) + 1))
                    active.add(task)
                    launched += 1
                peak = max(peak, len(active))
                dispatch_at = now + batch / args.rps
            last_pending = len(active)
            await asyncio.sleep(0.005)
        if active:
            stage_rows.extend(await asyncio.gather(*active))
        samples.extend(stage_rows)
        for row in stage_rows:
            if row.get('status') in {401, 403, 429}:
                stop_reason = stop_reason or f'HTTP {row["status"]}'
        wall = perf_counter() - started
        count = len(stage_rows)
        successes = sum(row['outcome'] == 'success' for row in stage_rows)
        error_rate = (count - successes) / count if count else None
        if count >= args.error_window and error_rate > args.max_error_rate:
            stop_reason = stop_reason or 'stage error rate exceeded'
        latency = distribution([row['latency_ms'] for row in stage_rows if row['outcome'] == 'success'])
        meets_slo = (not stop_reason and peak == users and successes >= args.min_stage_samples
                     and error_rate <= args.max_error_rate and 'p95' in latency
                     and latency['p95'] <= args.max_p95_ms)
        held_fraction = time_at_target / args.hold
        summaries.append({'stage': index, 'target_users': users, 'peak_in_flight': peak,
                          'seconds': round(wall, 3), 'requests': count, 'successes': successes,
                          'failures': count - successes, 'success_rate': successes / count if count else None,
                          'error_rate': error_rate, 'rps': round(count / wall, 3),
                          'successful_rps': round(successes / wall, 3),
                          'http_error_rate': sum(row['outcome'] == 'http_error' for row in stage_rows) / count if count else None,
                          'timeout_rate': sum(row['outcome'] == 'timeout' for row in stage_rows) / count if count else None,
                          'latency_ms': latency, 'peak_stage_slo_met': meets_slo,
                          'hold_fraction_at_target': round(held_fraction, 3),
                          'sustainability_criteria_met': meets_slo and held_fraction >= 0.9})
        last_target = users
    return samples + resource_samples, {
        'stages': summaries, 'stop_reason': stop_reason,
        'dispatch_pattern': 'synchronized batches' if args.profile == 'concurrent' else 'spaced requests',
        'maximum_sustainable_concurrency_observed': max(
            (stage['target_users'] for stage in summaries if stage['sustainability_criteria_met']),
            default=None),
        'latency_by_route_ms': {route: distribution([row['latency_ms'] for row in samples
                                                    if row['route'] == route and row['outcome'] == 'success'])
                                for route in ROUTES},
    }
