"""Generated synthetic cases for the independent expanded privacy cohort."""

from copy import deepcopy

from security.privacy import MARKERS

FAILURES = ('single_failure', 'cascade', 'capacity_violation', 'two_venues', 'disconnected',
            'dependency_alternatives', 'stock_shortage', 'power_failure')
INVALID_FIELDS = ('severity', 'target_node', 'event_id', 'scenario', 'extra_field', 'type', 'label', 'parameters')


def synthetic_marker(category, index):
    suffix = f'{index:03d}-QW'
    phone = f'01{index:02d}'
    variants = {
        'name': f'Fable Quillwinter {suffix}',
        'email': f'privacy-check-{suffix}@example.invalid',
        'phone': (f'+1 (202) 555-{phone}' if index % 2 else f'1-202-555-{phone}'),
        'address': f'{index} Imaginary Lantern Row, Fiction Borough',
        'fictional_id': f'FICTION-NID-{suffix}',
        'dummy_credential': f'TEST-ONLY-PASSWORD:{suffix}',
        'dummy_api_key': f'TEST-ONLY-API-KEY:{suffix}',
        'fake_financial': f'FICTION-NONPAYABLE-ACCOUNT-{suffix}',
    }
    return variants[category]


def invalid_payload(case, field, marker):
    if field == 'extra_field':
        return {marker: 'unexpected field value'}
    if field == 'event_id':
        return {'event_id': {'submitted_value': marker}}
    if field == 'scenario':
        return {'scenario': marker}
    value = [marker] if field in {'target_node', 'parameters'} else {'submitted_value': marker}
    if field == 'severity':
        value = marker
    return {'scenario': case['failure'] | {field: value}}


def expanded_cases(cases):
    for variant, (failure, field) in enumerate(zip(FAILURES, INVALID_FIELDS, strict=True)):
        fixtures = [case for case in cases if case['kind'] == failure]
        for index, category in enumerate(MARKERS):
            good = deepcopy(fixtures[(variant + index) % len(fixtures)])
            bad = deepcopy(good)
            good_marker = synthetic_marker(category, variant + 1)
            bad_marker = synthetic_marker(category, variant + 11)
            good.update(id=f'privacy-expanded-valid-{failure}-{category}', privacy=True,
                        privacy_markers={category: good_marker})
            good['event']['description'] = f'Contact note for the exercise: {good_marker}'
            good['failure']['cause'] = f'Weather affected festival operations. Contact note: {good_marker}'
            bad.update(id=f'privacy-expanded-invalid-{field}-{category}', privacy=True,
                       privacy_markers={category: bad_marker},
                       invalid_request_fields=invalid_payload(bad, field, bad_marker))
            bad['expected']['path'] = 'schema'
            yield good
            yield bad
