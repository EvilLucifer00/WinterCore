"""Run in the backend interpreter, independently of the HTTP services."""

import argparse
import json
import random
import sys
import tracemalloc
from time import perf_counter

from utils.runtime import ROOT, seconds_ms

sys.path.insert(0, str(ROOT / 'backend'))

from app.engine.graph.graph_builder import USING_NETWORKX, build_graph
from app.engine.graph.graph_validator import validate_graph
from app.engine.simulation.failure_injector import inject_failure
from app.engine.simulation.propagation import get_direct_dependencies, get_indirect_dependencies, propagate_failure
from app.engine.simulation.simulator import run_baseline, run_simulation

DISRUPTED = {'failed', 'blocked', 'degraded'}


def fixture(size, topology, seed):
    rng = random.Random(seed)
    nodes = [f'n{i}' for i in range(size)]
    if topology == 'chain':
        edges = [(i - 1, i) for i in range(1, size)]
    elif topology == 'dense':
        width = 12
        edges = [(j, i) for i in range(1, size)
                 for j in range(max(0, (i // width - 1) * width), min(i, (i // width) * width))]
        edges += [(0, i) for i in range(1, min(width, size))]
    else:
        split = size // 2 if topology == 'disconnected' else size
        edges = [(offset + rng.randrange(i // 2 + 1), offset + i)
                 for offset, count in ((0, split), (split, size - split)) for i in range(1, count)]
        if topology == 'cyclic':
            edges.extend([(size - 2, size - 1), (size - 1, size - 2)])
    pairs = sorted({(nodes[a], nodes[b]) for a, b in edges})
    event = {'id': 'synthetic_graph', 'occasion': 'concert', 'expected_attendees': size,
             'arrangements': [{'id': node, 'name': node, 'type': 'infrastructure', 'attributes': {}}
                              for node in nodes],
             'dependencies': [{'source': a, 'target': b, 'type': 'all_required'} for a, b in pairs]}
    roots = ['n0', f'n{size // 2}'] if topology == 'disconnected' else ['n0', 'n1']
    return event, pairs, roots


def closure(edges, roots):
    """Independent edge-relaxation oracle for required dependencies."""
    affected = set(roots)
    while True:
        expanded = affected | {target for source, target in edges if source in affected}
        if expanded == affected:
            return affected
        affected = expanded


def scores(actual, expected):
    tp, fp, fn = len(actual & expected), len(actual - expected), len(expected - actual)
    return tp, fp, fn


def scenario(root):
    return {'type': 'power_failure', 'severity': 100, 'target_node': root}


def memory_peak(event):
    tracemalloc.start()
    try:
        run_simulation(event, scenario('n0'))
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def measure(event, edges, roots, topology, expected, repeat):
    row = {'suite': 'algorithms', 'size': len(event['arrangements']), 'edges': len(edges),
           'topology': topology, 'trial': repeat, 'outcome': 'failed'}
    phase = 'build'
    try:
        start = perf_counter()
        graph = build_graph(event)
        row['build_ms'] = seconds_ms(start)
        if topology == 'cyclic':
            phase = 'validate'
            start = perf_counter()
            check = validate_graph(graph)
            row.update(validation_ms=seconds_ms(start), cycle_detected=bool(check['cycles']),
                       outcome='cycle_rejected' if not check['valid'] and check['cycles'] else 'failed')
            return row
        phase = 'traversal'
        start = perf_counter()
        reached = set(get_direct_dependencies(graph, roots[0])) | set(get_indirect_dependencies(graph, roots[0]))
        row['traversal_ms'] = seconds_ms(start)
        row['traversal_match'] = reached == (expected[0] - {roots[0]})
        phase = 'propagation'
        _, state = run_baseline(event, graph)
        inject_failure(state, scenario(roots[0]))
        start = perf_counter()
        propagate_failure(graph, state, roots[0])
        row['propagation_ms'] = seconds_ms(start)
        actual = {node for node, status in state.get_node_statuses().items() if status in DISRUPTED}
        row['tp'], row['fp'], row['fn'] = scores(actual, expected[0])
        phase = 'full_simulation'
        start = perf_counter()
        full, _ = run_simulation(event, scenario(roots[0]))
        row['simulation_ms'] = seconds_ms(start)
        row['simulation_match'] = {node for node, status in full['node_statuses'].items()
                                   if status in DISRUPTED} == expected[0]
        phase = 'multi_root'
        _, state = run_baseline(event, graph)
        for root in roots:
            inject_failure(state, scenario(root))
        start = perf_counter()
        for root in roots:
            propagate_failure(graph, state, root)
        row['multi_root_ms'] = seconds_ms(start)
        actual = {node for node, status in state.get_node_statuses().items() if status in DISRUPTED}
        row['multi_tp'], row['multi_fp'], row['multi_fn'] = scores(actual, expected[1])
        phase = 'memory'
        if repeat == 1:
            row['peak_python_bytes'] = memory_peak(event)
        if (row['traversal_match'] and row['simulation_match']
                and not any(row[key] for key in ('fp', 'fn', 'multi_fp', 'multi_fn'))):
            row['outcome'] = 'success'
    except Exception as error:
        row.update(failure_phase=phase, error=type(error).__name__)
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sizes', nargs='+', type=int, required=True)
    parser.add_argument('--trials', type=int, required=True)
    parser.add_argument('--seed', type=int, required=True)
    args = parser.parse_args()
    rows = []
    for size in args.sizes:
        for topology in ('sparse', 'dense', 'disconnected', 'cyclic', 'chain'):
            event, edges, roots = fixture(size, topology, args.seed + size)
            expected = (closure(edges, roots[:1]), closure(edges, roots))
            rows.extend(measure(event, edges, roots, topology, expected, trial)
                        for trial in range(1, args.trials + 1))
    print(json.dumps({'rows': rows, 'networkx': USING_NETWORKX,
                      'recursion_limit': sys.getrecursionlimit(), 'engine_python': sys.version}))


if __name__ == '__main__':
    main()
