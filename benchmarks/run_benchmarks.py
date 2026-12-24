import argparse
import asyncio
import json
import os
import platform
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import httpx

from datasets.scenarios import dataset
from integration.workflow import Requester, finish_log_evidence, privacy_cases, workflow
from performance.load import load, one_request
from utils.runtime import HOME, ROOT, api_url, python_for, services

PROFILES = json.loads((HOME / 'config/profiles.json').read_bytes())


@dataclass
class LiveBudget:
    request_cap: int
    token_cap: int
    spend_cap: Decimal | None
    input_per_request: int
    output_per_request: int
    input_per_million: Decimal | None
    output_per_million: Decimal | None
    requests: int = 0

    @property
    def per_request_usd(self):
        if self.input_per_million is None or self.output_per_million is None:
            return None
        return (self.input_per_request * self.input_per_million
                + self.output_per_request * self.output_per_million) / 1_000_000

    def reserve(self):
        after = self.requests + 1
        if after > self.request_cap or after * (self.input_per_request + self.output_per_request) > self.token_cap:
            return False
        if self.per_request_usd is None or self.spend_cap is None or after * self.per_request_usd > self.spend_cap:
            return False
        self.requests = after
        return True

    def summary(self):
        return {'requests_reserved': self.requests, 'request_cap': self.request_cap,
                'max_reserved_tokens': self.requests * (self.input_per_request + self.output_per_request),
                'token_cap': self.token_cap,
                'estimated_upper_cost_usd': str(self.requests * self.per_request_usd)
                if self.per_request_usd is not None else None,
                'spend_cap_usd': str(self.spend_cap) if self.spend_cap is not None else None}


def setting(parser, name, default=None, **kwargs):
    value = os.getenv('SEASONFORGE_' + name.replace('-', '_').upper())
    if value is not None:
        if kwargs.get('action') == argparse.BooleanOptionalAction:
            default = value.lower() in {'1', 'true', 'yes'}
        elif 'nargs' in kwargs:
            default = [kwargs.get('type', str)(item) for item in value.replace(',', ' ').split()]
        else:
            default = kwargs.get('type', str)(value)
    parser.add_argument('--' + name, default=default, **kwargs)


def options():
    parser = argparse.ArgumentParser(description='SeasonForge benchmark and reporting suite')
    setting(parser, 'suite', ['performance', 'workflow', 'graphs'], nargs='+',
            choices=('performance', 'workflow', 'graphs'))
    setting(parser, 'backend-url')
    setting(parser, 'environment', 'deployment')
    setting(parser, 'profile', 'baseline', choices=PROFILES)
    setting(parser, 'users', nargs='+', type=int)
    for name in ('ramp', 'hold', 'rps'):
        setting(parser, name, type=float)
    setting(parser, 'request-budget', type=int)
    setting(parser, 'timeout', 25.0, type=float)
    setting(parser, 'error-window', 8, type=int)
    setting(parser, 'max-error-rate', 0.1, type=float)
    setting(parser, 'max-cpu-pct', 200.0, type=float)
    setting(parser, 'max-rss-mib', 768.0, type=float)
    setting(parser, 'max-p95-ms', 500.0, type=float)
    setting(parser, 'min-stage-samples', 20, type=int)
    setting(parser, 'case-limit', 140, type=int)
    setting(parser, 'graph-sizes', [10, 50, 100, 250, 500, 1000, 5000], nargs='+', type=int)
    setting(parser, 'graph-trials', 3, type=int)
    setting(parser, 'graph-timeout', 240, type=int)
    setting(parser, 'seed', 18037, type=int)
    setting(parser, 'reports-dir', HOME / 'reports', type=Path)
    setting(parser, 'heavy-approved', False, action=argparse.BooleanOptionalAction)
    setting(parser, 'remote-writes', False, action=argparse.BooleanOptionalAction)
    setting(parser, 'workflow-graph-only', False, action=argparse.BooleanOptionalAction)
    setting(parser, 'repeat-agent', True, action=argparse.BooleanOptionalAction)
    setting(parser, 'estimate-only', False, action=argparse.BooleanOptionalAction)
    setting(parser, 'provider', 'unknown')
    setting(parser, 'model', 'unknown')
    setting(parser, 'live-request-cap', 0, type=int)
    setting(parser, 'live-token-cap', 0, type=int)
    setting(parser, 'live-spend-cap-usd', type=Decimal)
    setting(parser, 'input-per-request', 0, type=int)
    setting(parser, 'output-per-request', 0, type=int)
    setting(parser, 'input-per-million', type=Decimal)
    setting(parser, 'output-per-million', type=Decimal)
    args = parser.parse_args()
    defaults = PROFILES[args.profile]
    for key in ('users', 'ramp', 'hold', 'rps', 'request_budget'):
        if getattr(args, key) is None:
            setattr(args, key, defaults['requests' if key == 'request_budget' else key])
    if not (0 <= args.max_error_rate <= 1 and all(1 <= n <= 100 for n in args.users)
            and all(10 <= n <= 5000 for n in args.graph_sizes) and args.ramp >= 0
            and 0 <= args.case_limit <= 140 and all(value > 0 for value in (
                args.hold, args.rps, args.timeout, args.graph_trials, args.graph_timeout,
                args.request_budget, args.error_window, args.min_stage_samples, args.max_p95_ms,
                args.max_cpu_pct, args.max_rss_mib))):
        parser.error('Invalid profile settings. Users must be 1–100 and graph sizes 10–5,000.')
    if args.backend_url:
        try:
            args.backend_url = api_url(args.backend_url)
        except ValueError as error:
            parser.error(str(error))
    if args.live_request_cap < 0 or args.live_token_cap < 0 or args.input_per_request < 0 or args.output_per_request < 0:
        parser.error('Budget parameters must be nonnegative.')
    try:
        invalid_pricing = any(not value.is_finite() or value < 0 for value in (
            args.live_spend_cap_usd, args.input_per_million, args.output_per_million) if value is not None)
    except InvalidOperation:
        invalid_pricing = True
    if invalid_pricing:
        parser.error('Pricing and spend limits must be finite and nonnegative.')
    if args.backend_url and args.live_request_cap and (
        not args.remote_writes or not args.live_token_cap or not args.input_per_request
        or not args.output_per_request or args.provider == 'unknown' or args.model == 'unknown'
        or any(value is None for value in (args.live_spend_cap_usd, args.input_per_million, args.output_per_million))
    ):
        parser.error('Live recovery requires approved writes, provider and model, audited per-request input and output bounds, token and spend caps, and pricing.')
    short_local_concurrency = (not args.backend_url and args.profile == 'concurrent'
                               and max(args.users) <= 50 and args.hold <= 15
                               and args.rps <= 20 and args.request_budget <= 400)
    heavy = 'performance' in args.suite and (
        args.profile in {'stress', 'spike', 'soak'} or (max(args.users) > 10 and not short_local_concurrency) or
        (bool(args.backend_url) and (args.profile == 'concurrent' and max(args.users) > 1
                                    or args.rps > 2 or args.request_budget > 100 or args.hold > 45)))
    heavy = heavy or (bool(args.backend_url) and args.remote_writes and 'workflow' in args.suite and args.case_limit > 5)
    if heavy and not args.heavy_approved and not args.estimate_only:
        parser.error('This profile requires explicit heavy-test approval. Use --estimate-only to review impact.')
    return args


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def estimates(args, budget):
    tokens = budget.input_per_request + budget.output_per_request
    planned = min(3 * args.case_limit, budget.request_cap, budget.token_cap // tokens) if tokens else 0
    cost = budget.per_request_usd
    if cost is None or budget.spend_cap is None:
        planned = 0
    elif cost > 0:
        planned = min(planned, int(budget.spend_cap // cost))
    return {'performance_requests_cap': args.request_budget, 'performance_dispatches_per_second_cap': args.rps,
            'performance_scheduled_seconds': (args.ramp + args.hold) * len(args.users),
            'maximum_configured_virtual_users': max(args.users), 'workflow_cases_cap': args.case_limit,
            'remote_preflight_requests': int(bool(args.backend_url)),
            'live_recovery_budget': budget.summary(),
            'reserved_cost_per_live_request_usd': str(cost) if cost is not None else None,
            'planned_max_potentially_billable_requests_within_budget': planned,
            'planned_max_cost_usd': str(planned * cost) if cost is not None else None}


async def run_http(args, metadata, result, cases, budget):
    async with services(args, metadata) as (backend, agent, processes, logs):
        if args.backend_url:
            probe = await one_request(backend, 'health', 0, 1)
            probe['suite'] = 'preflight'
            result['rows'].append(probe)
            if probe['outcome'] != 'success':
                result['notes'].append(f'Deployment health preflight failed ({probe.get("status", probe["outcome"])}).')
                return
        if 'performance' in args.suite:
            rows, summaries = await load(backend, args, processes)
            result['rows'].extend(rows)
            result['performance'] = summaries
        if 'workflow' not in args.suite:
            return
        if args.backend_url and not args.remote_writes:
            result['notes'].append('Remote workflow requires approval to create and delete isolated test events.')
            return
        api = Requester(backend, 1 / args.rps if args.backend_url else 0)
        direct = Requester(agent) if agent else None
        samples = cases[:args.case_limit]
        if agent and not args.workflow_graph_only:
            samples += list(privacy_cases(cases))
        if args.workflow_graph_only:
            result['notes'].append('Graph-only workflow coverage stops after event creation, graph generation, validation and cleanup.')
        rows, privacy = [], []
        for index, case in enumerate(samples, 1):
            row = await workflow(api, direct, case, args, metadata['workspace'], privacy, budget)
            rows.append(row)
            if index % 20 == 0 or index == len(samples):
                print(f'Workflow {index}/{len(samples)}: {sum(sample["outcome"] == "success" for sample in rows)} passed', flush=True)
            if args.backend_url and str(row.get('failure_status')) in {'401', '403', '429', 'TimeoutError', 'ReadTimeout'}:
                result['notes'].append('Remote workflow stopped after an access, rate or timeout error.')
                break
        finish_log_evidence(logs, rows, privacy)
        if first := next((row for row in rows if row.get('direct_agent_ms') is not None), None):
            first['agent_request_class'] = 'first_observed_after_process_start'
            for row in rows:
                if row is not first and 'direct_agent_ms' in row:
                    row['agent_request_class'] = 'subsequent_request'
        result['rows'].extend(rows + privacy)


def run_graphs(args, result):
    command = [python_for('backend'), '-m', 'algorithms.graph', '--sizes', *map(str, args.graph_sizes),
               '--trials', str(args.graph_trials), '--seed', str(args.seed)]
    try:
        output = subprocess.run(command, cwd=HOME, capture_output=True, text=True, timeout=args.graph_timeout,
                                env=os.environ | {'PYTHONDONTWRITEBYTECODE': '1'}, check=True)
        engine = json.loads(output.stdout)
        result['rows'].extend(engine.pop('rows'))
        result['metadata']['graph_runtime'] = engine
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError, ValueError) as error:
        result['notes'].append(f'Graph worker exited without a result ({type(error).__name__}).')


def main():
    args = options()
    budget = LiveBudget(args.live_request_cap, args.live_token_cap, args.live_spend_cap_usd,
                        args.input_per_request, args.output_per_request, args.input_per_million,
                        args.output_per_million)
    impact = estimates(args, budget)
    if args.estimate_only:
        print(json.dumps(impact, indent=2))
        return 0
    start = perf_counter()
    cases = dataset()
    timestamp = datetime.now(UTC).isoformat()
    metadata = {'timestamp_utc': timestamp, 'git_commit': git('rev-parse', 'HEAD'),
                'tracked_tree_modified': bool(git('status', '--porcelain', '--untracked-files=no')),
                'operating_system': platform.platform(), 'python': platform.python_version(),
                'tool_versions': {name: version(name) for name in ('httpx', 'pydantic', 'psutil', 'matplotlib')},
                'target': args.backend_url or 'isolated loopback',
                'environment': args.environment if args.backend_url else 'local memory, single Uvicorn worker per service',
                'provider': args.provider if args.backend_url else 'none',
                'model': args.model if args.backend_url else 'deterministic MockPlanner',
                'dataset_size': len(cases),
                'settings': {key: str(value) if isinstance(value, (Path, Decimal)) else value
                             for key, value in vars(args).items()}, 'estimated_impact': impact}
    result = {'metadata': metadata, 'performance': {}, 'rows': [], 'notes': []}
    if 'graphs' in args.suite:
        print('Running graph trials in the backend interpreter.', flush=True)
        run_graphs(args, result)
    if set(args.suite) & {'workflow', 'performance'}:
        try:
            asyncio.run(run_http(args, metadata, result, cases, budget))
        except (RuntimeError, httpx.HTTPError, OSError) as error:
            result['notes'].append(f'HTTP runner stopped ({type(error).__name__}): {error}')
    metadata['live_budget'] = budget.summary()
    metadata['elapsed_seconds'] = round(perf_counter() - start, 3)
    from reports import reporting
    reporting.write(args.reports_dir, result, cases)
    print(f'Reports written to {args.reports_dir.resolve()}', flush=True)
    return 1 if result['notes'] and not result['rows'] else 0


if __name__ == '__main__':
    sys.exit(main())
