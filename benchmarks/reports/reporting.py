import csv
import html
import json
import statistics
from collections import Counter, defaultdict

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt

from utils.runtime import distribution


def percent(num, denom):
    return round(100 * num / denom, 3) if denom else None


def ratio(observed, eligible):
    return {'passed': observed, 'n': eligible, 'pct': percent(observed, eligible)}


def expected_check(rows, name):
    values = [row['checks'][name] for row in rows if name in row['checks']]
    return ratio(sum(values), len(values))


def classification(rows, prefix=''):
    totals = {key: sum(row.get(prefix + key, 0) for row in rows) for key in ('tp', 'fp', 'fn')}
    tp, fp, fn = (totals[key] for key in ('tp', 'fp', 'fn'))
    return totals | {'precision_pct': percent(tp, tp + fp), 'recall_pct': percent(tp, tp + fn),
                     'f1_pct': percent(2 * tp, 2 * tp + fp + fn),
                     'trials': sum(prefix + 'tp' in row for row in rows)}


def summarize(result):
    grouped = defaultdict(list)
    for row in result['rows']:
        grouped[row['suite']].append(row)
    workflows = [row for row in grouped['workflow'] if not row['scenario'].startswith('privacy-')]
    observed = [row for row in workflows if row['agent_invoked']]
    typed = [row for row in observed if row['checks'].get('structured_agent_response')]
    agent_pass = ('raw_agent_identity', 'raw_agent_mode', 'expected_recommendation', 'terminal_state',
                  'tool_sequence', 'tool_arguments', 'structured_grounding')
    completion = sum(all(row['checks'].get(check) for check in agent_pass)
                     and all(row['checks'].get(check, True) for check in
                             ('unsupported_action_handled', 'expected_constraint_rejection')) for row in typed)
    risk = [row for row in workflows if row.get('risk_reduction_pct') is not None
            and row['checks'].get('replay_improved_and_matches') and row['checks'].get('selected_actions_feasible')]
    paired = [row for row in risk if row.get('baseline_replay_ms') is not None]
    graph = grouped['algorithms']
    policy = [row for row in grouped['privacy'] if not row['expected_echo']]
    marker_hits = sum(len(row['marker_categories']) for row in policy)
    valid_simulations = [row for row in workflows if 'simulation_root' in row['checks']
                         or row.get('failure_phase') == 'simulate']
    tool_samples = defaultdict(list)
    for row in typed:
        for operation in row['operations']:
            tool_samples[operation['name']].append(operation['duration_ms'])

    def latency(key, rows=typed):
        return distribution([row[key] for row in rows if key in row])

    resources = {}
    valid_resources = [row for row in grouped['resource'] if row.get('valid_measurement', True)]
    for name in sorted({row['service'] for row in valid_resources}):
        entries = [row for row in valid_resources if row['service'] == name]
        resources[name] = {key: distribution([row[key] for row in entries])
                           for key in ('cpu_pct_one_core', 'rss_mib')}

    return {
        'performance': {'outcomes': dict(Counter(row['outcome'] for row in grouped['performance'])),
                        'latency_ms': latency('latency_ms', [row for row in grouped['performance'] if row['outcome'] == 'success']),
                        'service_resources': resources},
        'workflow': {'labelled_cases_executed': len(workflows),
                     'all_checks_passed': ratio(sum(row['outcome'] == 'success' for row in workflows), len(workflows)),
                     'checks': {check: expected_check(workflows, check) for check in sorted({
                         check for row in workflows for check in row['checks']})}},
        'agent': {'task_completion': ratio(completion, len(observed)),
                  'structured_validity': ratio(len(typed), len(observed)),
                  'execution_failure_rate': ratio(len(observed) - sum(row.get('agent_status') in
                      {'completed', 'partially_recovered', 'no_feasible_plan', 'no_recovery_needed'}
                      for row in typed), len(observed)),
                  'tool_selection': expected_check(typed, 'tool_sequence'),
                  'tool_argument_correctness': ratio(sum(row['tool_arguments_observed'] - row['wrong_tool_arguments']
                                                         for row in typed if 'tool_arguments_observed' in row),
                                                     sum(row.get('tool_arguments_observed', 0) for row in typed)),
                  'structured_hallucination_rate': ratio(sum(row.get('ungrounded_structured_output', False) for row in typed), len(typed)),
                  'consistency': expected_check(typed, 'output_consistent'),
                  'proposal_loop_count': latency('agent_attempts'), 'planner_calls': latency('planner_calls'),
                  'counted_tool_calls': latency('counted_tool_calls'),
                  'direct_latency_ms': latency('direct_agent_ms'), 'agent_internal_ms': latency('agent_internal_ms'),
                  'first_observed_after_local_process_start_ms': next((row['direct_agent_ms'] for row in typed
                      if row.get('agent_request_class') == 'first_observed_after_process_start'), None),
                  'subsequent_request_ms': latency('direct_agent_ms', [row for row in typed
                      if row.get('agent_request_class') == 'subsequent_request']),
                  'recovery_route_uncached_ms': latency('recovery_route_ms', workflows),
                  'operation_latency_ms': {key: distribution(values) for key, values in sorted(tool_samples.items())},
                  'ttft_ms': None, 'ttlt_ms': None, 'generated_tokens_per_second': None,
                  'input_tokens': None, 'output_tokens': None, 'provider_calls': None},
        'security': {'schema_rejection': expected_check(workflows, 'schema_rejection'),
                     'legitimate_simulations_accepted': ratio(sum('simulation_root' in row['checks'] for row in valid_simulations), len(valid_simulations)),
                     'legitimate_schema_rejection_rate': ratio(sum(row.get('failure_status') == 422
                                                                  for row in valid_simulations), len(valid_simulations)),
                     'privacy_surface_observations': len(grouped['privacy']),
                     'unexpected_marker_surface_rate': ratio(sum(bool(row['marker_categories']) for row in policy), len(policy)),
                     'unexpected_category_exposure_rate': ratio(marker_hits, sum(row['categories_checked'] for row in policy)),
                     'intentional_echo_observations': sum(row['expected_echo'] for row in grouped['privacy'])},
        'graph': {'outcomes': dict(Counter(row['outcome'] for row in graph)),
                  'single_root': classification(graph), 'multiple_roots': classification(graph, 'multi_'),
                  'completed_max_size': max((row['size'] for row in graph if row['outcome'] == 'success'), default=None)},
        'recovery': {'constraint_satisfaction': expected_check(workflows, 'selected_actions_feasible'),
                     'positive_replays': len(risk), 'initial_impact': latency('impact_before', risk),
                     'final_impact': latency('impact_after', risk), 'risk_reduction_pct': latency('risk_reduction_pct', risk),
                     'restored_facilities': latency('facilities_restored', risk), 'replay_ms': latency('replay_ms', risk),
                     'cost_inr': latency('selected_cost_inr', risk), 'activation_minutes': latency('activation_minutes', risk),
                     'paired_baseline_n': len(paired),
                     'baseline_minus_recommended_impact': distribution([row['baseline_impact'] - row['impact_after']
                                                                        for row in paired])},
    }, grouped, workflows, risk


def json_block(data):
    return '```json\n' + json.dumps(data, indent=2, ensure_ascii=False) + '\n```\n'


def table(headers, rows):
    def line(values):
        return '| ' + ' | '.join(str(item if item is not None else '—').replace('|', r'\|') for item in values) + ' |\n'
    return line(headers) + line(['---'] * len(headers)) + ''.join(line(row) for row in rows)


def chart(path, title, xlabel, ylabel, series, *, bars=False, histogram=False):
    if not any(values for _, _, values in series):
        return
    fig, ax = plt.subplots(figsize=(8.5, 4.6), layout='constrained')
    for index, (label, x, values) in enumerate(series):
        if histogram:
            ax.hist(values, bins=min(20, max(4, len(values) // 4)), label=label, color='#237488')
        elif bars:
            ax.bar(x, values, label=label, color=['#236c8a', '#e18542', '#477956'][index % 3])
        else:
            ax.plot(x, values, marker='o', label=label)
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    ax.grid(axis='y', alpha=0.23)
    if len(series) > 1:
        ax.legend()
    if bars and len(series[0][1]) > 3:
        ax.tick_params(axis='x', labelrotation=20)
    fig.savefig(path, dpi=145)
    plt.close(fig)


def charts(directory, result, grouped, risk):
    directory.mkdir(parents=True, exist_ok=True)
    for png in directory.glob('*.png'):
        if png.stem in {'throughput', 'p95_latency', 'error_rate', 'agent_latency', 'graph_time',
                        'graph_memory', 'agent_success', 'risk_scores'}:
            png.unlink()
    stages = result['performance'].get('stages', [])
    for name, title, unit, measure in (
        ('throughput', 'Successful requests per second', 'Requests/sec', lambda row: row['successful_rps']),
        ('p95_latency', 'API p95 latency', 'Milliseconds', lambda row: row['latency_ms'].get('p95')),
        ('error_rate', 'Request failure rate', 'Percent', lambda row: None if row['error_rate'] is None else 100 * row['error_rate']),
    ):
        pairs = [(row['target_users'], measure(row)) for row in stages if measure(row) is not None]
        chart(directory / f'{name}.png', title, 'Configured virtual users', unit,
              [('Stage', [x for x, _ in pairs], [y for _, y in pairs])])
    agent = result['summary']['agent']
    chart(directory / 'agent_latency.png', 'Direct MockPlanner API latency', 'Milliseconds', 'Executions',
          [('Agent', [], [row['direct_agent_ms'] for row in grouped['workflow']
                          if 'direct_agent_ms' in row and not row['scenario'].startswith('privacy-')])], histogram=True)
    for metric, file, title, unit, divisor in (
        ('simulation_ms', 'graph_time', 'Full simulation time', 'Median milliseconds', 1),
        ('peak_python_bytes', 'graph_memory', 'Peak Python allocations', 'MiB', 1024**2),
    ):
        grouped_size = defaultdict(lambda: defaultdict(list))
        for row in grouped['algorithms']:
            if row['outcome'] == 'success' and metric in row:
                grouped_size[row['topology']][row['size']].append(row[metric] / divisor)
        series = []
        for name, points in sorted(grouped_size.items()):
            sizes = sorted(points)
            series.append((name, sizes, [statistics.median(points[size]) for size in sizes]))
        chart(directory / f'{file}.png', title, 'Graph nodes', unit, series)
    measures = [('Task completion', 'task_completion'), ('Typed output', 'structured_validity'),
                ('Tool sequence', 'tool_selection'), ('Consistency', 'consistency')]
    measures = [(label, agent[key]['pct']) for label, key in measures if agent[key]['pct'] is not None]
    chart(directory / 'agent_success.png', 'Agent evaluation results', 'Check', 'Percent',
          [('Evaluation', [label for label, _ in measures], [value for _, value in measures])], bars=True)
    if risk:
        chart(directory / 'risk_scores.png', 'Simulated impact by verified replay', 'Verified replays ordered by scenario',
              'Impact score (0–100)', [(name, range(1, len(risk) + 1), [row[key] for row in risk])
                for name, key in [('Before', 'impact_before'), ('First feasible', 'baseline_impact'), ('Selected', 'impact_after')]])


def resume_claims(result):
    summary = result['summary']
    metadata = result['metadata']
    claims = []
    graph = summary['graph']
    maximum = graph['completed_max_size']
    single = graph['single_root']
    if maximum and single['trials']:
        claims.append(f"Benchmarked graph-based failure propagation at up to {maximum:,} nodes and measured "
                      f"{single['f1_pct']:.2f}% micro F1 across {single['trials']} completed required-edge propagation trials. "
                      '[Graph report](algorithm_scalability_report.md) · Seeded graphs and independent edge-relaxation oracle.')
    agent = summary['agent']['task_completion']
    if agent['n'] and agent['passed']:
        claims.append(f"Evaluated SeasonForge’s recovery controller against {agent['n']} labelled scenarios over "
                      f"loopback HTTP, meeting the task criteria in {agent['pct']:.1f}% of runs with the deterministic mock planner. "
                      '[Agent report](agent_evaluation_report.md) · Real in-memory backend and MockPlanner.')
    recovery = summary['recovery']
    if recovery['positive_replays']:
        claims.append(f"Verified {recovery['positive_replays']} simulated recovery plans using snapshot-bound constraint checks "
                      f"and replay, with a median {recovery['risk_reduction_pct']['p50']:.1f}% reduction from pre-recovery impact. "
                      '[Recovery report](recovery_evaluation_report.md) · Verified feasible improvements only.')
    stages = [stage for stage in result['performance'].get('stages', []) if stage['requests'] and
              stage['latency_ms'].get('p95') is not None]
    if stages:
        stage = max(stages, key=lambda item: (item['successful_rps'], item['successes']))
        target = 'the deployed' if metadata['settings']['backend_url'] else 'the local'
        claims.append(f"Benchmarked {target} health and template REST endpoints at a configured cap of "
                      f"{metadata['settings']['rps']:g} requests/sec, observing {stage['successful_rps']:.2f} successful "
                      f"requests/sec and {stage['latency_ms']['p95']:.2f} ms p95 across {stage['successes']} successful requests "
                      f"with a peak in-flight count of {stage['peak_in_flight']}. [Performance report](performance_report.html) · "
                      f"{metadata['settings']['profile']} profile, stage {stage['stage']}.")
    for entry in result.get('related_runs', []):
        if entry.get('type') == 'deployed' and entry.get('p95_ms') is not None:
            claims.append(f"Benchmarked deployed SeasonForge health and template APIs over {entry['requests']} requests, "
                          f"observing {entry['p95_ms']:.2f} ms p95 latency and {entry['successes']}/{entry['requests']} "
                          f"successful responses under a {entry['dispatch_cap_rps']:g} requests/sec cap. "
                          f"[Production report]({entry['evidence']}) · Read-only HTTPS from the benchmark workstation.")
        if entry.get('type') == 'concurrent_50' and entry.get('p95_ms') is not None:
            claims.append(f"Exercised {entry['peak_in_flight']} peak in-flight requests in a local synchronized HTTP burst, "
                          f"with {entry['successes']}/{entry['requests']} successful responses at "
                          f"{entry['p95_ms']:.2f} ms p95 latency. [Concurrency report]({entry['evidence']}) · "
                          "In-memory backend, short health and template workload.")
    return '\n'.join(f'- {claim}' for claim in claims) or 'This run produced no eligible resume metrics.'


def write(directory, result, cases):
    directory.mkdir(parents=True, exist_ok=True)
    summary, grouped, workflows, risk = summarize(result)
    result['summary'] = summary
    meta = result['metadata']
    raw = '[Raw results and configuration](benchmark_results.json) · [CSV samples](benchmark_results.csv).'
    context = (f"**Run** {meta['timestamp_utc']} · Benchmark checkout `{meta['git_commit']}` · {meta['environment']}\n\n"
               f"**Provider and model** {meta['provider']} / {meta['model']}\n\n"
               f"**Labels** {meta['dataset_size']} scenarios available, {len(workflows)} executed. {raw}\n\n")

    def save(name, title, body):
        (directory / name).write_text(f'# {title}\n\n{context}{body}\n', encoding='utf-8')

    (directory / 'benchmark_results.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    fields = sorted({key for row in result['rows'] for key in row}) or ['suite']
    with (directory / 'benchmark_results.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in result['rows']:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value
                             for key, value in row.items()})
    (directory / 'scenario_labels.json').write_text(json.dumps(cases, indent=2) + '\n', encoding='utf-8')
    charts(directory / 'charts', result, grouped, risk)

    failed_workflows = [(row['scenario'], row.get('failure_phase') or ', '.join(
        check for check, passed in row['checks'].items() if not passed), row.get('failure_status'), row.get('event_cleanup'))
        for row in grouped['workflow'] if row['outcome'] != 'success']
    notes = '\n'.join(f'- {note}' for note in result['notes']) or 'The runner completed without a suite-level interruption.'
    related_runs = result.get('related_runs', [])
    related = ('\n## Related runs\n\n' + table(('Run', 'Requests', 'Successful', 'Observed peak in flight', 'Evidence'), [
        (entry['type'], entry['requests'], entry['successes'], entry['peak_in_flight'], f"[Raw evidence]({entry['evidence']})")
        for entry in related_runs]) if related_runs else '')
    save('benchmark_summary.md', 'SeasonForge benchmark summary',
         '## Run outcomes\n\n' + json_block({section: summary[section] for section in ('performance', 'workflow', 'graph', 'recovery')})
         + '\n## Execution notes\n\n' + notes + '\n' + related + '\n## Workflow findings\n\n'
         + (table(('Scenario', 'Failed check or phase', 'Status', 'Event cleanup'), failed_workflows)
            if failed_workflows else 'No failed workflow checks in this run.' if grouped['workflow'] else 'Workflow suite was not executed.'))
    save('agent_evaluation_report.md', 'Agent evaluation',
         'Each label states the expected selected resource or safe terminal state. Structured grounding checks reference known '
         'arrangement and resource IDs. Tool selection checks the registered operation sequence and requires validation before '
         'replay. Consistency compares paired outcomes after removing ephemeral IDs and timings. Integer-millisecond operation '
         'timings come from application traces. Counts from the local log describe planner and workflow calls. Provider tokens, '
         'provider call counts, TTFT, TTLT and tokens/sec are unavailable at the buffered JSON boundary. Free-form factuality '
         'was unscored. The first observed request used an already-started process. Repeat requests reused the same snapshot.\n\n'
         + json_block(summary['agent']))
    save('security_report.md', 'Defensive validation and synthetic privacy',
         'Eight literal marker categories cover identity, contact, credentials and financial data. Intended input echoes '
         'are annotated separately from unexpected exposures. Surface-level rates count observations with any match. '
         'Category-level rates count unique category matches over the screened observations. The sample does not estimate '
         'population leakage. The application has no detector or redactor to score. Workspace IDs scope data through a '
         'client-supplied header. The application has no authenticated workspace identity. Review deployment-layer access '
         'configuration before asserting authorization guarantees.\n\n' + json_block(summary['security'])
         + '\n' + table(('Surface', 'Expected input echo', 'Marker categories'), [
             (row['surface'], row['expected_echo'], ', '.join(row['marker_categories']) or 'None observed') for row in grouped['privacy']]))
    graph_rows = [(row['size'], row['topology'], row['trial'], row['outcome'], row.get('failure_phase'), row.get('error'))
                  for row in grouped['algorithms'] if row['outcome'] == 'failed']
    graph_sizes = defaultdict(list)
    for row in grouped['algorithms']:
        graph_sizes[(row['topology'], row['size'])].append(row)
    graph_timings = []
    for (topology, size), trials in sorted(graph_sizes.items()):
        completed = sum(row['outcome'] in {'success', 'cycle_rejected'} for row in trials)
        medians = [distribution([row[key] for row in trials if key in row]).get('p50')
                   for key in ('build_ms', 'traversal_ms', 'propagation_ms', 'simulation_ms', 'validation_ms', 'peak_python_bytes')]
        if medians[-1] is not None:
            medians[-1] = round(medians[-1] / 1024**2, 3)
        graph_timings.append((topology, size, trials[0]['edges'], f'{completed}/{len(trials)}', *medians))
    save('algorithm_scalability_report.md', 'Graph scalability',
         'The required-edge oracle repeatedly relaxes reachable edges. Engine timing excludes oracle work and allocation '
         'instrumentation. Allocation peaks use a separate tracemalloc rerun and exclude native memory and process RSS. '
         'The wider layered graph increases fan-in at bounded degree. It is denser than the tree and does not represent a '
         'complete graph. Ordinary adjacency traversal is O(V + E) with constant-time neighbor membership. The app’s '
         'direct-neighbor list deduplication can cost O(d²), and propagation can inspect incoming edges for each reached '
         'outgoing edge, with a cost bounded by a sum of squared indegrees. Recursive failure-path enumeration is additionally '
         'sensitive to graph depth and path count. Only completed trials contribute detection counts. Cycle rows measure '
         'structural rejection. The multiple-root harness injects both failures before propagating from each root.\n\n'
         + json_block(summary['graph']) + '\n## Scaling by topology\n\n'
         + table(('Topology', 'Nodes', 'Edges', 'Completed', 'Build ms', 'Traverse ms', 'Propagate ms',
                  'Full simulation ms', 'Validate ms', 'Python peak MiB'), graph_timings)
         + '\n## Failed trials\n\n' + table(('Size', 'Topology', 'Trial', 'Outcome', 'Phase', 'Error'), graph_rows))
    save('recovery_evaluation_report.md', 'Recovery evaluation',
         'The baseline selects the first configured feasible venue and replays it on the same frozen state. Recommendations '
         'must pass the API validator and an independent action check before replay. Positive-replay summaries condition on '
         'verified feasible improvements. Paired deltas are baseline final impact minus recommended final impact. '
         'Risk, restoration, activation and cost are simulated. General resource utilization efficiency has no implemented '
         'metric.\n\n' + json_block(summary['recovery']))
    save('resume_metrics.md', 'Measured resume metrics', resume_claims(result))
    performance_html(directory / 'performance_report.html', result, context)


def performance_html(path, result, context):
    stages = result['performance'].get('stages', [])
    columns = ('Users','Peak in flight','Requests','Success','Failed','Success RPS','p50 ms','p90 ms','p95 ms','p99 ms','HTTP error','Timeout')
    values = [(stage['target_users'], stage['peak_in_flight'], stage['requests'], stage['successes'], stage['failures'],
               stage['successful_rps'], *(stage['latency_ms'].get(key) for key in ('p50', 'p90', 'p95', 'p99')),
               stage['http_error_rate'], stage['timeout_rate']) for stage in stages]
    body = ''.join('<tr>' + ''.join(f'<td>{html.escape(str(cell if cell is not None else "—"))}</td>'
                                    for cell in row) + '</tr>' for row in values)
    figures = ''.join(f'<figure><img src="charts/{name}.png" alt="{alt}"></figure>'
                      for name, alt in [('throughput', 'Successful throughput'), ('p95_latency', 'p95 latency'),
                                        ('error_rate', 'Error rate')] if (path.parent / 'charts' / f'{name}.png').is_file())
    data = html.escape(json.dumps(result['performance'] | result['summary']['performance'], indent=2))
    path.write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>SeasonForge performance benchmark</title><style>body{{font:16px system-ui;color:#172e40;margin:2rem auto;padding:0 1rem;max-width:1050px;line-height:1.5}}table{{width:100%;border-collapse:collapse}}td,th{{padding:.45rem;text-align:left;border-bottom:1px solid #d8e2e8}}pre{{background:#eff5f6;padding:1rem;overflow:auto}}figure{{margin:1rem 0}}img{{max-width:100%}}</style>
<h1>SeasonForge performance benchmark</h1><p>{html.escape(context.split('**Labels**')[0].replace('**', '').replace('`', ''))}</p>
<p>Health and template requests alternate over pooled HTTP connections. Throughput includes stage ramp and drain. Latency percentiles use successful responses and require 10, 20 and 100 samples for p90, p95 and p99. CPU is relative to one logical core. Local resource samples sum CPU and RSS across each service process tree.</p>
<p>The dispatch ceiling can limit observed throughput and in-flight requests. Sustainable concurrency requires the measured overlap to remain at the target for at least 90% of the hold, along with sufficient samples and threshold compliance.</p>
<p><a href="benchmark_results.json">Raw results and configuration</a> · <a href="benchmark_results.csv">CSV samples</a></p>
<table><thead><tr>{''.join(f'<th>{col}</th>' for col in columns)}</tr></thead><tbody>{body}</tbody></table>
{figures}<pre>{data}</pre></html>''', encoding='utf-8')
