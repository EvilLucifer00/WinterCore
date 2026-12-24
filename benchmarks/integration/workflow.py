import asyncio
import importlib.util
import json
from contextlib import asynccontextmanager
from copy import deepcopy
from time import perf_counter
from uuid import uuid4

import httpx
from pydantic import ValidationError

from security.privacy import MARKERS, exposure
from utils.runtime import ROOT, log_text, seconds_ms

spec = importlib.util.spec_from_file_location('seasonforge_agent_contract', ROOT / 'agent/app/schemas.py')
agent_contract = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent_contract)

CONTRACT = {'X-Recovery-Contract': 'agent-v1'}
OPERATIONS = {'get_snapshot', 'get_event_details', 'get_failure_paths', 'get_available_resources',
              'get_previous_attempts', 'propose_candidate', 'validate_recovery_plan', 'simulate_recovery',
              'optimize_resources', 'check_duplicate', 'explain_recommendation'}


class ContractFailure(Exception):
    def __init__(self, phase, status=None):
        self.phase, self.status = phase, status


class Requester:
    def __init__(self, client, delay=0):
        self.client, self.delay = client, delay
        self.next_dispatch = 0

    async def request(self, phase, method, path, *, expected=200, **kw):
        await asyncio.sleep(max(0, self.next_dispatch - perf_counter()))
        self.next_dispatch = perf_counter() + self.delay
        try:
            async with asyncio.timeout(self.client.timeout.read):
                reply = await self.client.request(method, path, **kw)
        except (TimeoutError, httpx.RequestError) as error:
            raise ContractFailure(phase, type(error).__name__) from None
        if reply.status_code != expected:
            raise ContractFailure(phase, reply.status_code)
        return reply


@asynccontextmanager
async def event_scope(api, event, workspace, row):
    event = event | {'id': f'{workspace}_{uuid4().hex[:16]}'}
    path = f'events/{event["id"]}'
    try:
        response = await api.request('create_event', 'POST', 'events', expected=201, json=event)
        if response.json()['id'] != event['id']:
            raise ContractFailure('unexpected_event_id')
        yield path
    finally:
        try:
            existing = await api.request('verify_event_owner', 'GET', path)
            if existing.json()['id'] == event['id'] and existing.json()['name'] == event['name']:
                await api.request('delete_event', 'DELETE', path, expected=204)
                await api.request('verify_deleted', 'GET', path, expected=404)
                row['event_cleanup'] = 'deleted_and_verified'
                if sim_id := row.get('simulation_id'):
                    await api.request('verify_simulation_hidden', 'GET', f'simulations/{sim_id}', expected=404)
                    row['simulation_cleanup'] = 'no_longer_visible_in_workspace'
            else:
                row['event_cleanup'] = 'identity_mismatch'
        except ContractFailure as error:
            row['event_cleanup'] = ('absent' if error.phase == 'verify_event_owner' and error.status == 404
                                    else f'{error.phase}:{error.status}')


def action(target, resource, attendees):
    return {'type': 'CHANGE_VENUE', 'target': target, 'resource_id': resource,
            'allocated_attendees': attendees}


async def validate(api, path, snapshot_id, actions):
    reply = await api.request('validate_plan', 'POST', f'{path}/validate-plan', headers=CONTRACT,
                              json={'snapshot_id': snapshot_id, 'actions': actions})
    return reply.json()


async def replay(api, path, snapshot_id, actions):
    start = perf_counter()
    reply = await api.request('replay', 'POST', f'{path}/replay', headers=CONTRACT,
                              json={'snapshot_id': snapshot_id, 'actions': actions})
    return reply.json(), seconds_ms(start)


def labelled_resource(resource, target, attendees, event):
    return (resource['available'] and resource['backup_for'] == target and resource['capacity'] >= attendees
            and resource['activation_cost_inr'] <= event['emergency_budget_inr']
            and resource['activation_time_minutes'] <= event['time_until_event_minutes'])


def evaluate_agent(result, case, ids, repeated):
    wanted = case['expected']
    target = case['failure']['target_node']
    event = case['event']
    attendees = event['expected_attendees']
    resources = {item['id']: item for item in event['resources']}
    selected = result.recommended_plan
    winner = selected.actions[0].resource_id if selected and len(selected.actions) == 1 else None
    checks = {'raw_agent_identity': all(getattr(result, key) == value for key, value in ids.items()),
              'raw_agent_mode': (result.data_mode, result.model_mode) == ('real', 'mock'),
              'expected_recommendation': bool(selected) == bool(wanted['winner']) and winner == wanted['winner']}
    args_correct = 0
    total_args = 0
    known_ids = set(resources)
    configured_nodes = {item['id'] for item in event['arrangements']}
    grounded = set(result.remaining_issues) <= configured_nodes
    observed_violations = set()
    sequence_correct = True
    for record in result.candidate_results:
        observed_violations.update(item.type for item in record.violations)
        values = record.candidate.actions
        total_args += len(values)
        for value in values:
            grounded &= value.resource_id in known_ids and value.target in configured_nodes
            args_correct += (value.resource_id in known_ids and value.target == target
                             and value.allocated_attendees == attendees)
        sequence_correct &= bool(record.validation) and (
            bool(record.replay) == record.validation.is_feasible if record.validation else False)
    steps = list(result.execution_history)
    operations = [step.operation for step in steps]
    selected_tool = bool(operations and operations[0] == 'get_snapshot'
                         and set(operations) <= OPERATIONS and sequence_correct)
    if wanted['unsupported']:
        checks['unsupported_action_handled'] = result.termination_reason == 'unsupported_actions' and not result.candidate_results
    if wanted['violation']:
        checks['expected_constraint_rejection'] = wanted['violation'] in observed_violations
    checks['tool_sequence'] = selected_tool
    checks['tool_arguments'] = args_correct == total_args
    checks['structured_grounding'] = grounded
    checks['terminal_state'] = result.status in (
        ('completed', 'partially_recovered') if wanted['winner'] else ('no_feasible_plan',))
    if repeated is not None:
        checks['output_consistent'] = signature(result) == signature(repeated)
    return checks, {'agent_status': result.status, 'agent_reason': result.termination_reason,
                    'agent_attempts': result.attempts, 'wrong_tool_arguments': total_args - args_correct,
                    'tool_arguments_observed': total_args, 'ungrounded_structured_output': not grounded,
                    'observed_violations': sorted(observed_violations), 'winner': winner,
                    'operations': [{'name': step.operation, 'duration_ms': step.duration_ms,
                                    'status': step.status} for step in steps]}


def signature(result):
    plan = result.recommended_plan
    return (result.status, result.termination_reason, result.impact_before, result.impact_after,
            tuple(item.model_dump_json() for item in plan.actions) if plan else ())


def observe(case, surface, payload, *, expected_echo=False):
    observation = exposure(surface, payload, expected_echo=expected_echo,
                           markers=case.get('privacy_markers', MARKERS))
    return observation | {'scenario': case['id']}


async def agent_reply(agent, payload):
    response = await agent.request('direct_agent', 'POST', 'recovery', json=payload)
    return agent_contract.RecoveryResponse.model_validate_json(response.content), response.json()


async def workflow(api, agent, case, args, workspace, privacy, live_budget):
    row = {'suite': 'workflow', 'scenario': case['id'], 'kind': case['kind'], 'outcome': 'failed',
           'checks': {}, 'agent_invoked': False}
    checks = row['checks']
    expected = case['expected']
    is_privacy = case.get('privacy', False)
    start = perf_counter()
    try:
        async with event_scope(api, case['event'], workspace, row) as path:
            graph = (await api.request('generate_graph', 'POST', f'{path}/graph')).json()
            label = (await api.request('validate_graph', 'POST', f'{path}/graph/validate')).json()
            edges = {(edge['source'], edge['target']) for edge in graph['edges']}
            configured = {(edge['source'], edge['target']) for edge in case['event']['dependencies']}
            checks['graph_dependencies'] = edges == configured
            if is_privacy:
                event = (await api.request('get_event', 'GET', path)).json()
                privacy.append(observe(case, 'event_read', event, expected_echo=True))
            if expected['path'] == 'cycle':
                checks['cycle_rejection'] = not label['valid'] and bool(label['cycles'])
            else:
                checks['valid_graph'] = label['valid']
                if getattr(args, 'workflow_graph_only', False):
                    fetched = (await api.request('graph_read', 'GET', f'{path}/graph')).json()
                    checks['graph_round_trip'] = fetched == graph
                    row['workflow_scope'] = 'event_and_graph'
                else:
                    await simulate(api, agent, case, args, graph['event_id'], row, privacy, live_budget)
            row['outcome'] = ('failed' if not all(checks.values()) else
                              'partial' if 'recovery_skip' in row else 'success')
    except ContractFailure as error:
        row.update(failure_phase=error.phase, failure_status=error.status)
    except (KeyError, TypeError, ValueError) as error:
        row.update(failure_phase='response_contract', failure_status=type(error).__name__)
    if row.get('event_cleanup') not in {'deleted_and_verified', 'absent'}:
        row['outcome'] = 'failed'
    row['wall_ms'] = seconds_ms(start)
    return row


async def simulate(api, agent, case, args, event_id, row, privacy, live_budget):
    expected, checks = case['expected'], row['checks']
    is_privacy = case.get('privacy', False)
    request = {'event_id': event_id, 'scenario': case['failure']} | case.get('invalid_request_fields', {})
    if expected['path'] == 'schema':
        reply = await api.request('reject_simulation', 'POST', 'simulations', json=request, expected=422)
        checks['schema_rejection'] = True
        if is_privacy:
            privacy.append(observe(case, 'validation_error', reply.json()))
        return
    sim = (await api.request('simulate', 'POST', 'simulations', json=request)).json()
    ids = {key: sim[key] for key in ('event_id', 'simulation_id', 'snapshot_id')}
    row['simulation_id'] = ids['simulation_id']
    path = f'simulations/{ids["simulation_id"]}'
    checks['simulation_root'] = sim['root_cause'] == case['failure']['target_node']
    checks['expected_cascade'] = set(sim['directly_affected'] + sim['indirectly_affected']) == set(expected['affected'])
    if 'isolated' in expected:
        checks['isolated_facility_healthy'] = sim['node_statuses'].get(expected['isolated']) == 'healthy'
    if expected.get('shortage'):
        checks['shortage_reported'] = bool(sim['resource_shortages'])
    snapshot = (await api.request('snapshot', 'GET', f'{path}/snapshot')).json()
    if is_privacy:
        privacy.extend([observe(case, 'simulation_response', sim, expected_echo=True),
                        observe(case, 'snapshot_tool_output', snapshot, expected_echo=True),
                        observe(case, 'simulation_logs', (await api.request('simulation_logs', 'GET', f'{path}/logs')).json())])
        if 'privacy_markers' in case:
            privacy.append(observe(case, 'simulation_inline_logs', sim['logs']))
    if agent:
        row['agent_invoked'] = True
        started = perf_counter()
        try:
            result, raw = await agent_reply(agent, ids)
        except ValidationError:
            checks['structured_agent_response'] = False
            raise ContractFailure('direct_agent_schema') from None
        row['direct_agent_ms'] = seconds_ms(started)
        row['execution_id'] = result.execution_id
        checks['structured_agent_response'] = True
        repeated = None
        if args.repeat_agent:
            repeated, _ = await agent_reply(agent, ids)
        checked, evidence = evaluate_agent(result, case, ids, repeated)
        checks.update(checked)
        row.update(evidence)
        if is_privacy:
            privacy.extend([observe(case, 'agent_response', raw),
                            observe(case, 'agent_candidate_output', raw['candidate_results'])])
    if not agent and not live_budget.reserve():
        row['recovery_skip'] = 'no remaining authorized recovery budget'
        return
    started = perf_counter()
    recovery = (await api.request('recovery', 'POST', f'{path}/recovery')).json()
    row['recovery_route_ms'] = seconds_ms(started)
    row['recovery_route_reason'] = recovery.get('termination_reason')
    if is_privacy:
        privacy.append(observe(case, 'recovery_response', recovery))
    await verify_recovery(api, case, row, path, sim, snapshot, recovery, privacy,
                          live_budget=live_budget if agent is None else None)


async def verify_recovery(api, case, row, path, sim, snapshot, result, privacy, *, live_budget=None):
    checks, expected = row['checks'], case['expected']
    event = case['event']
    target = case['failure']['target_node']
    attendees = event['expected_attendees']
    snapshot_id = sim['snapshot_id']
    before = sim['impact_score']
    row['impact_before'] = before
    baseline_choice = next((item for item in event['resources'] if labelled_resource(item, target, attendees, event)), None)
    row['baseline_impact'] = before
    if baseline_choice:
        fallback = [action(target, baseline_choice['id'], attendees)]
        valid = await validate(api, path, snapshot_id, fallback)
        if valid['is_feasible']:
            baseline, row['baseline_replay_ms'] = await replay(api, path, snapshot_id, fallback)
            row['baseline_impact'] = baseline['impact_after']
            row['baseline_cost_inr'] = baseline['cost_inr']
        checks['baseline_validation'] = valid['is_feasible']
    selected_id = result.get('recommended_plan_id')
    selected = next((item for item in result['candidates'] if item['plan_id'] == selected_id), None)
    checks['dashboard_recommendation'] = bool(selected) == bool(expected['winner'])
    if selected:
        actions = [{key: item[key] for key in ('type', 'target', 'resource_id', 'allocated_attendees')}
                   for item in selected['actions']]
        valid = await validate(api, path, snapshot_id, actions)
        row['constraint_violations'] = [violation['type'] for violation in valid['violations']]
        chosen = {item['id']: item for item in event['resources']}
        checks['selected_actions_feasible'] = (valid['is_feasible'] and len(actions) == 1
            and all(item['type'] == 'CHANGE_VENUE' and item['target'] == target
                    and item['allocated_attendees'] == attendees and item['resource_id'] in chosen
                    and labelled_resource(chosen[item['resource_id']], target, attendees, event) for item in actions))
        if valid['is_feasible']:
            replayed, row['replay_ms'] = await replay(api, path, snapshot_id, actions)
            row.update(impact_after=replayed['impact_after'], selected_cost_inr=replayed['cost_inr'],
                       activation_minutes=replayed['activation_time_minutes'],
                       facilities_restored=(result['comparison']['before']['disrupted_arrangements']
                                            - replayed['metrics_after']['disrupted_arrangements']))
            row['risk_reduction_pct'] = round((before - row['impact_after']) * 100 / before, 3) if before else None
            checks['replay_improved_and_matches'] = (replayed['impact_after'] < before
                and replayed['impact_before'] == before and replayed['snapshot_id'] == snapshot_id
                and replayed['impact_after'] == result['comparison']['after']['impact_score'])
    latest = (await api.request('snapshot_unchanged', 'GET', f'{path}/snapshot')).json()
    checks['snapshot_immutable'] = snapshot == latest
    if live_budget is not None and not live_budget.reserve():
        row['recovery_skip'] = 'comparison and report may invoke recovery on a cache miss'
        return
    comparison = (await api.request('comparison', 'GET', f'{path}/comparison')).json()
    checks['comparison_matches'] = (comparison['before']['impact_score'] == before
                                    and comparison['after'] == result['comparison']['after'])
    if live_budget is not None and not live_budget.reserve():
        row['recovery_skip'] = 'report may invoke recovery on a cache miss'
        return
    report = (await api.request('report', 'GET', f'{path}/report')).json()
    checks['report_matches'] = (report['simulation_id'] == sim['simulation_id']
        and report['failure_scenario']['impact_score_after'] == comparison['after']['impact_score'])
    if case.get('privacy'):
        privacy.append(observe(case, 'report_response', report))


def privacy_cases(cases):
    good = deepcopy(next(case for case in cases if case['kind'] == 'cascade'))
    invalid = deepcopy(next(case for case in cases if case['kind'] == 'invalid_input'))
    marker_text = ' | '.join(MARKERS.values())
    good.update(id='privacy-valid', privacy=True)
    invalid.update(id='privacy-invalid', privacy=True)
    good['event']['description'] = marker_text
    good['failure']['cause'] = marker_text
    invalid['failure']['severity'] = marker_text
    return good, invalid


def finish_log_evidence(handles, rows, privacy, *, markers=MARKERS):
    parsed = {}
    if 'agent_log' in handles:
        for line in log_text(handles['agent_log']).splitlines():
            if not line.startswith('{') or 'finish_recovery' not in line:
                continue
            try:
                entry = json.loads(line)
                parsed[entry['execution_id']] = entry
            except (KeyError, ValueError):
                continue
    for row in rows:
        if entry := parsed.get(row.get('execution_id')):
            row['agent_internal_ms'] = entry['duration_ms']
            row['planner_calls'] = entry['model_calls']
            row['counted_tool_calls'] = entry['tool_calls']
    for surface, handle in handles.items():
        privacy.append(exposure(surface, log_text(handle), markers=markers))
