"""Measure the unchanged original fixtures or the expanded synthetic cohort over loopback."""

import argparse
import asyncio
import json
from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from datasets.privacy_scenarios import expanded_cases
from datasets.scenarios import dataset
from integration.workflow import Requester, finish_log_evidence, privacy_cases, workflow
from run_benchmarks import git
from security.privacy import MARKERS
from utils.runtime import log_text, services


def fixture_digest(cases):
    return sha256(json.dumps(cases, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def summarize(observations):
    screened = [row for row in observations if not row['expected_echo']]
    category_count = sum(row['categories_checked'] for row in screened)
    surfaced = sum(bool(row['marker_categories']) for row in screened)
    matched = sum(len(row['marker_categories']) for row in screened)
    return {'observations': len(observations), 'screened_surfaces': len(screened),
            'surfaces_with_exposure': surfaced, 'surface_exposure_pct': 100 * surfaced / len(screened),
            'screened_marker_observations': category_count, 'marker_exposures': matched,
            'marker_exposure_pct': 100 * matched / category_count}


def coverage_checks(cases, rows, observations, logs_present):
    by_case = Counter((row.get('scenario'), row['surface']) for row in observations)
    case_results = {row['scenario']: row for row in rows}
    return {
        'all_workflows_passed': len(cases) == len(rows) and all(row['outcome'] == 'success' for row in rows),
        'all_events_cleaned_up': all(row.get('event_cleanup') == 'deleted_and_verified' for row in rows),
        'all_validation_errors_sampled': all(by_case[case['id'], 'validation_error'] == 1
            for case in cases if case['expected']['path'] == 'schema'),
        'all_valid_surfaces_sampled': all(by_case[case['id'], surface] == 1
            for case in cases if case['expected']['path'] == 'agent'
            for surface in ('event_read', 'simulation_response', 'snapshot_tool_output', 'simulation_logs',
                            'agent_response', 'agent_candidate_output', 'recovery_response', 'report_response')
            + (('simulation_inline_logs',) if 'privacy_markers' in case else ())),
        'operational_context_controls_observed': all(any(row.get('scenario') == case['id']
            and row['surface'] == 'snapshot_tool_output' and row['marker_categories']
            for row in observations) for case in cases if case['expected']['path'] == 'agent'),
        'all_invalid_requests_rejected': all(case_results[case['id']]['checks'].get('schema_rejection')
            for case in cases if case['expected']['path'] == 'schema'),
        'both_service_logs_sampled': logs_present and all(by_case[None, name] == 1
                                                          for name in ('backend_log', 'agent_log')),
    }


async def measure(cohort):
    source = dataset()
    cases = list(privacy_cases(source) if cohort == 'original' else expanded_cases(source))
    meta = {'timestamp_utc': datetime.now(UTC).isoformat(), 'commit': git('rev-parse', 'HEAD'),
            'tracked_tree_modified': bool(git('status', '--porcelain', '--untracked-files=no')),
            'cohort': cohort, 'case_count': len(cases), 'fixture_sha256': fixture_digest(cases),
            'environment': 'loopback HTTP, memory backend, deterministic mock planner'}
    args = SimpleNamespace(backend_url=None, timeout=25, repeat_agent=True, workflow_graph_only=False)
    rows, observations = [], []
    async with services(args, meta) as (backend, agent, _, logs):
        backend_api, agent_api = Requester(backend), Requester(agent)
        for index, case in enumerate(cases, 1):
            rows.append(await workflow(backend_api, agent_api, case, args, meta['workspace'], observations, None))
            if index % 32 == 0 or index == len(cases):
                print(f'{cohort} cohort: {index}/{len(cases)} cases exercised', flush=True)
        log_markers = MARKERS if cohort == 'original' else {
            f'{case["id"]}/{category}': marker
            for case in cases for category, marker in case['privacy_markers'].items()
        }
        finish_log_evidence(logs, rows, observations, markers=log_markers)
        logs_present = all(log_text(log).strip() for log in logs.values())
    return {'metadata': meta, 'checks': coverage_checks(cases, rows, observations, logs_present),
            'summary': summarize(observations), 'workflows': rows, 'observations': observations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cohort', choices=('original', 'expanded'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--require-clean', action='store_true')
    args = parser.parse_args()
    result = asyncio.run(measure(args.cohort))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'checks': result['checks'], 'summary': result['summary']}, indent=2))
    return int(not all(result['checks'].values()) or (
        args.require_clean and bool(result['summary']['surfaces_with_exposure'])))


if __name__ == '__main__':
    raise SystemExit(main())
