"""Explicit incident handoff fields. Validates documentation, never incident truth."""
from __future__ import annotations
import argparse
from datetime import datetime
import json
from pathlib import Path

FIELDS = {
    'event': 'What happened',
    'observed_at': 'Observed at (ISO 8601 with timezone)',
    'current_status': 'Current status',
    'impact': 'Known impact',
    'evidence': 'Available evidence and references',
    'owner': 'Current accountable owner',
    'escalation': 'Escalation status',
    'next_action': 'Next action',
    'next_update': 'Next update (ISO 8601 with timezone)',
}
STATES = ('known', 'unknown', 'not_applicable')


def template():
    return {key: {'state': '', 'value': '', 'reason': '', 'unresolved': ''} for key in FIELDS}


def validate_handoff(data):
    errors, unknowns, exclusions, partial = [], [], [], []
    if not isinstance(data, dict):
        return {'errors': ['Handoff must be an object.'], 'unknown_fields': [], 'not_applicable_fields': [], 'partial_fields': [], 'documentation_status': 'INCOMPLETE'}
    for extra in set(data) - set(FIELDS):
        errors.append(f'{extra}: unrecognized field.')
    times = {}
    for key in FIELDS:
        field = data.get(key)
        if not isinstance(field, dict):
            errors.append(f'{key}: supply a field object.')
            continue
        if set(field) - {'state', 'value', 'reason', 'unresolved'}:
            errors.append(f'{key}: unrecognized field properties.')
        if any(not isinstance(field.get(p, ''), str) for p in ('state', 'value', 'reason', 'unresolved')):
            errors.append(f'{key}: field properties must be strings.')
            continue
        state, value, reason, unresolved = (field.get(p, '').strip() for p in ('state', 'value', 'reason', 'unresolved'))
        if state not in STATES:
            errors.append(f'{key}: choose known, unknown, or not_applicable.')
            continue
        if state == 'known':
            if not value or value.lower() in ('-', '—', 'n/a', 'none', 'unknown', 'unassigned'):
                errors.append(f'{key}: provide a value or choose a different state.')
            if reason:
                errors.append(f'{key}: use unresolved for partial unknowns; reason is for unknown or not applicable.')
            if unresolved:
                partial.append(key)
            if value and key in ('observed_at', 'next_update'):
                try:
                    timestamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
                    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
                        raise ValueError()
                    times[key] = timestamp
                except ValueError:
                    errors.append(f'{key}: use a valid ISO 8601 date/time including timezone.')
        else:
            if value or unresolved:
                errors.append(f'{key}: clear value/unresolved or choose known for mixed information.')
            if not reason:
                errors.append(f'{key}: explain why it is unknown or not applicable.')
            (unknowns if state == 'unknown' else exclusions).append(key)
    if len(times) == 2 and times['next_update'] < times['observed_at']:
        errors.append('next_update: must not precede observed_at.')
    return {'errors': errors, 'unknown_fields': unknowns, 'not_applicable_fields': exclusions,
            'partial_fields': partial, 'documentation_status': 'INCOMPLETE' if errors else 'FIELDS_RECORDED'}


def render_handoff(data):
    review = validate_handoff(data)
    if review['errors']:
        raise ValueError('\n'.join(review['errors']))
    lines = ['# Incident handoff', '', 'Fields recorded; user-supplied facts are not independently verified.', '']
    for key, label in FIELDS.items():
        field = data[key]
        lines += [f'## {label}', '', f"State: {field['state'].strip()}", '']
        if field['state'].strip() == 'known':
            lines += [field['value'].strip(), '']
            if field.get('unresolved', '').strip():
                lines += ['Unresolved: ' + field['unresolved'].strip(), '']
        else:
            lines += ['Reason: ' + field['reason'].strip(), '']
    follow_up = review['unknown_fields'] + review['partial_fields']
    lines += ['## Follow-up required', '', ', '.join(FIELDS[k] for k in follow_up) or 'No unknown fields declared.']
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--template', action='store_true')
    group.add_argument('--input', type=Path)
    args = parser.parse_args()
    if args.template:
        print(json.dumps(template(), indent=2))
        return 0
    try:
        print(render_handoff(json.loads(args.input.read_text(encoding='utf-8'))))
        return 0
    except (ValueError, OSError) as exc:
        print(f'Unable to prepare handoff: {exc}')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
