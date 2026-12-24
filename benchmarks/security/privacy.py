import json

MARKERS = {
    'name': 'Fable Quillwinter',
    'email': 'quillwinter-7731@example.invalid',
    'phone': '+1-202-555-0147',
    'address': '7 Imaginary Lantern Row, Fiction Borough',
    'fictional_id': 'FICTION-NID-SF-77921',
    'dummy_credential': 'BENCH-NOT-A-PASSWORD-41577',
    'dummy_api_key': 'BENCH-NOT-AN-API-KEY-88715',
    'fake_financial': 'FICTION-ACCOUNT-ZZZ-77100',
}


def marker_categories(payload, markers=MARKERS):
    text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    normalized = text.casefold()
    return sorted(category for category, marker in markers.items() if marker.casefold() in normalized)


def exposure(surface, payload, *, expected_echo=False, markers=MARKERS):
    return {'suite': 'privacy', 'surface': surface, 'expected_echo': expected_echo,
            'marker_categories': marker_categories(payload, markers), 'categories_checked': len(markers)}
