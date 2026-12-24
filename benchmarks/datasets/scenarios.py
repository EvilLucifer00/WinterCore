import json
from copy import deepcopy
from itertools import product

from utils.runtime import ROOT

CONFIGURATIONS = (
    ('concert', 'Frostline', 320, 35_000, 50),
    ('wedding', 'Lantern', 180, 26_000, 45),
    ('christmas_carnival', 'Juniper', 850, 48_000, 75),
    ('concert', 'Snowdrift', 1200, 65_000, 90),
    ('wedding', 'Bluebell', 95, 20_000, 40),
    ('christmas_carnival', 'Solstice', 2600, 80_000, 100),
    ('concert', 'Boreal', 3800, 120_000, 120),
    ('wedding', 'Glacier', 470, 45_000, 60),
    ('christmas_carnival', 'Icefield', 5100, 150_000, 135),
    ('concert', 'Northstar', 7200, 190_000, 160),
)

KINDS = ('single_failure', 'cascade', 'exact_limits', 'capacity_violation', 'budget_violation',
         'deadline_violation', 'unavailable_backup', 'two_venues', 'disconnected',
         'dependency_alternatives', 'stock_shortage', 'power_failure', 'cyclic_graph', 'invalid_input')


def dataset():
    path = ROOT / 'backend' / 'tests' / 'fixtures' / 'sample_event.json'
    template = json.loads(path.read_bytes())
    return [scenario(template, config, kind) for config, kind in product(CONFIGURATIONS, KINDS)]


def scenario(template, config, kind):
    occasion, title, attendance, budget, deadline = config
    event = deepcopy(template)
    event.pop('id')
    event.update(name=f'Benchmark {title} {kind}', location='Synthetic festival site', occasion=occasion,
                 expected_attendees=attendance, emergency_budget_inr=budget, time_until_event_minutes=deadline)
    for arrangement in event['arrangements']:
        arrangement['attributes'] = {key: attendance if value == 5000 else value
                                     for key, value in arrangement['attributes'].items()}
    root = 'outdoor_venue'
    failure = {'type': 'venue_unavailable', 'target_node': root, 'severity': 95}
    label = {'path': 'agent', 'winner': 'reserved', 'affected': ['stage_setup', 'live_performance'],
             'violation': None, 'unsupported': False}

    def resource(identifier, *, capacity=attendance, cost=budget // 2, minutes=8, available=True):
        return {'id': identifier, 'name': identifier, 'type': 'venue', 'backup_for': root,
                'capacity': capacity, 'activation_cost_inr': cost, 'activation_time_minutes': minutes,
                'available': available}

    def add_node(identifier, name, node_type='infrastructure'):
        event['arrangements'].append({'id': identifier, 'name': name, 'type': node_type,
                                      'priority': 'high', 'attributes': {}})

    def edge(source, target, condition='ALL'):
        return {'source': source, 'target': target, 'condition': condition, 'type': 'all_required'}

    event['resources'] = [resource('reserved')]
    if kind == 'single_failure':
        event['dependencies'] = [edge('food_vendor', 'food_service')]
        label['affected'] = []
    elif kind == 'cascade':
        for i in range(1 + CONFIGURATIONS.index(config) % 4):
            node = f'crowd_service_{i}'
            add_node(node, f'Crowd service {i}')
            event['dependencies'].append(edge('live_performance' if not i else f'crowd_service_{i - 1}', node))
            label['affected'].append(node)
    elif kind == 'exact_limits':
        event['resources'] = [resource('reserved', cost=budget, minutes=deadline)]
    elif kind in {'capacity_violation', 'budget_violation', 'deadline_violation', 'unavailable_backup'}:
        params, violation = {
            'capacity_violation': ({'capacity': attendance - 1}, 'INSUFFICIENT_CAPACITY'),
            'budget_violation': ({'cost': budget + 1}, 'BUDGET_EXCEEDED'),
            'deadline_violation': ({'minutes': deadline + 1}, 'TIME_EXCEEDED'),
            'unavailable_backup': ({'available': False}, None),
        }[kind]
        event['resources'] = [resource('reserved', **params)]
        label.update(winner=None, violation=violation)
    elif kind == 'two_venues':
        event['resources'] = [resource('slow', cost=budget // 5, minutes=deadline - 1), resource('reserved')]
    elif kind == 'disconnected':
        add_node('remote_hall', 'Detached warming hall')
        label['isolated'] = 'remote_hall'
    elif kind == 'dependency_alternatives':
        add_node('alternate_platform', 'Alternative platform')
        event['dependencies'] = [edge(root, 'stage_setup', 'ANY'), edge('alternate_platform', 'stage_setup', 'ANY'),
                                 edge('stage_setup', 'live_performance')]
        label['affected'] = []
    elif kind in {'stock_shortage', 'power_failure'}:
        event['resources'] = []
        label.update(winner=None, unsupported=True, affected=[])
        if kind == 'stock_shortage':
            failure.update(type='merchandise_shortage', target_node='merchandise_booth',
                           parameters={'shortage_quantity': 1100})
            label['shortage'] = True
        else:
            add_node('primary_power', 'Primary power supply', 'power')
            event['dependencies'].extend([edge('primary_power', 'stage_setup'), edge('primary_power', 'food_service')])
            failure.update(type='power_failure', target_node='primary_power', severity=100)
            label['affected'] = ['stage_setup', 'food_service', 'live_performance']
    elif kind == 'cyclic_graph':
        event['dependencies'].append(edge('live_performance', root))
        label['path'] = 'cycle'
    elif kind == 'invalid_input':
        failure['severity'] = 101
        label['path'] = 'schema'

    # The real snapshot and model must cope with arrangement identifiers unique to each fixture.
    prefix = title.lower() + '_'
    for arrangement in event['arrangements']:
        arrangement['id'] = prefix + arrangement['id']
    for dependency in event['dependencies']:
        for endpoint in ('source', 'target'):
            dependency[endpoint] = prefix + dependency[endpoint]
    for item in event['resources']:
        item['backup_for'] = prefix + item['backup_for']
    failure['target_node'] = prefix + failure['target_node']
    label['affected'] = [prefix + node for node in label['affected']]
    if 'isolated' in label:
        label['isolated'] = prefix + label['isolated']
    return {'id': f'{title.lower()}-{kind}', 'kind': kind, 'event': event, 'failure': failure, 'expected': label}
