"""Bounded event specifications, independent of production and its validators."""
from copy import deepcopy
from itertools import product

ACTORS = ('a', 'b', 'c', 'd')
MODES = ('none', 'x', 'y', 'whole', 'z', 'foreign', 'other_fact', 'absent')
VALID = frozenset(('none', 'x', 'y', 'whole'))
BASE_TARGET = 'rep_000001'


def event(op, args, kwargs, outcome='append', reference=None):
    return dict(op=op, args=list(args), kwargs=kwargs, outcome=outcome, reference=reference)


def base():
    return [
        event('fact', ('f',), dict(subject='player', predicate='identity', value='host-secret')),
        event('fact', ('g',), dict(subject='player', predicate='identity', value='other-secret')),
        event('observe', ('a', 'f'), dict(details={'x': 1, 'y': 2})),
        event('observe', ('b', 'g'), dict(details={'x': 9})),
        event('observe', ('a', 'f'), dict(details={'x': 3, 'y': 4})),
        event('observe', ('a', 'f'), dict(details={'x': 5, 'y': 6})),
        event('report', ('a', 'b', 'obs_000001'), {}),
        event('report', ('b', 'c', BASE_TARGET), dict(details={'x': 1})),
    ]


def correction(method, mode, number, outcome):
    payload = {'x': 3, 'y': 4} if number == 1 else {'x': 5, 'y': 6}
    edges = {
        'none': {}, 'x': {'supersedes_fields': {BASE_TARGET: ['x']}},
        'y': {'supersedes_fields': {BASE_TARGET: ['y']}},
        'whole': {'supersedes': [BASE_TARGET]},
        'z': {'supersedes_fields': {BASE_TARGET: ['z']}},
        'foreign': {'supersedes': ['obs_000001']},
        'other_fact': {'supersedes': ['obs_000002']},
        'absent': {'supersedes': ['absent']},
    }
    args = ('b', 'f') if method == 'observe' else ('a', 'b', 'obs_000003' if number == 1 else 'obs_000004')
    return event(method, args, dict(details=payload, **edges[mode]), outcome)


def correction_allowed(first, second):
    """Independent coordinate rule for the selected v4 restore profile."""
    if second not in VALID:
        return False
    if first not in VALID or first == 'none' or second == 'none':
        return True
    return first != second and 'whole' not in (first, second)


def cases():
    for m1, m2, first, second in product(('observe', 'report'), ('observe', 'report'), MODES, MODES):
        yield (f'correction:{m1}:{m2}:{first}:{second}', base() + [
            correction(m1, first, 1, 'append' if first in VALID else 'reject'),
            correction(m2, second, 2, 'append' if correction_allowed(first, second) else 'reject'),
        ])
    for name, steps in (
        ('retry_plain', [event('report', ('a', 'b', 'obs_000001'), {}, 'retry', BASE_TARGET)]),
        ('retry_partial', [event('report', ('a', 'b', 'obs_000001'), dict(details={'y': 2})),
                           event('report', ('a', 'b', 'obs_000001'), dict(details={'y': 2}), 'retry', 'rep_000003')]),
        ('retry_correction', [correction('report', 'x', 1, 'append'),
                              event('report', ('a', 'b', 'obs_000003'), dict(details={'x': 3, 'y': 4}, supersedes_fields={BASE_TARGET: ['x']}), 'retry', 'rep_000003')]),
        ('unauthorized_speaker', [event('report', ('d', 'b', 'obs_000001'), {}, 'reject')]),
        ('invented_payload', [event('report', ('b', 'd', BASE_TARGET), dict(details={'x': 99}), 'reject')]),
        ('reenrichment', [event('report', ('c', 'd', 'rep_000002'), dict(details={'x': 1, 'y': 2}), 'reject')]),
        ('return_to_ancestor', [event('report', ('c', 'a', 'rep_000002'), {}, 'reject')]),
        ('unknown_source', [event('report', ('a', 'd', 'absent'), {}, 'reject')]),
        ('unknown_fact', [event('observe', ('d', 'absent'), dict(details={'x': 1}), 'reject')]),
        ('empty_observation', [event('observe', ('d', 'f'), dict(details={}), 'reject')]),
        ('duplicate_fact', [event('fact', ('f',), dict(subject='player', predicate='identity', value='new'), 'reject')]),
        ('explicit_relay', [event('report', ('c', 'd', 'rep_000002'), {})]),
        ('source_correction_locality', [event('observe', ('a', 'f'), dict(details={'x': 7}, supersedes_fields={'obs_000001': ['x']}))]),
        ('independent_conflict', [event('observe', ('b', 'f'), dict(details={'x': 99}))]),
        ('equivalent_retry', [correction('report', 'x', 1, 'append'),
                              event('observe', ('d', 'f'), dict(details={'x': 3, 'y': 4})),
                              event('report', ('d', 'b', 'obs_000005'), dict(supersedes_fields={BASE_TARGET: ['x']}), 'equivalent', 'rep_000003'),
                              event('report', ('d', 'b', 'obs_000005'), dict(supersedes_fields={BASE_TARGET: ['x']}), 'retry', 'rep_000004')]),
        ('mixed_same_event', [event('observe', ('b', 'f'), dict(details={'x': 3}, supersedes=[BASE_TARGET], supersedes_fields={BASE_TARGET: ['x']}), 'reject')]),
        ('recovery_after_reject', [event('report', ('d', 'b', 'obs_000001'), {}, 'reject'), event('report', ('c', 'd', 'rep_000002'), {})]),
    ):
        yield name, base() + steps


def empty():
    return dict(snapshot_version=4, facts={}, records={}, actor_records={}, obs_counter=0, report_counter=0)


def expected_step(before, e):
    """Project the declared event outcome, not a reimplementation of admission."""
    state = deepcopy(before)
    op, args, kw, outcome = (e[k] for k in ('op', 'args', 'kwargs', 'outcome'))
    if outcome in ('reject', 'retry'):
        return state, e['reference']
    if op == 'fact':
        state['facts'][args[0]] = dict(subject=kw['subject'], predicate=kw['predicate'], value=kw['value'], metadata={})
        return state, args[0]
    if op == 'observe':
        actor, fact = args
        kind, counter, prefix, source, speaker = 'observation', 'obs_counter', 'obs', None, None
        details = kw['details']
    else:
        speaker, actor, source = args
        fact = state['records'][source]['fact_ref']
        kind, counter, prefix = 'report', 'report_counter', 'rep'
        details = kw.get('details', state['records'][source]['details'])
    state[counter] += 1
    rid = f'{prefix}_{state[counter]:06d}'
    equivalent = e['reference'] if outcome == 'equivalent' else None
    state['records'][rid] = dict(kind=kind, actor=actor, details=deepcopy(details), source_record=source,
                                source_actor=speaker, fact_ref=fact,
                                supersedes=[] if equivalent else deepcopy(kw.get('supersedes', [])),
                                supersedes_fields={} if equivalent else deepcopy(kw.get('supersedes_fields', {})),
                                equivalent_to=equivalent)
    state['actor_records'].setdefault(actor, []).append(rid)
    return state, rid


def visible(state, actor, current_only):
    """Project visible records directly from declarative relations."""
    records = state['records']
    full = {old for r in records.values() for old in r['supersedes']}
    fields = {(old, field) for r in records.values() for old, names in r['supersedes_fields'].items() for field in names}
    items = []
    for rid in state['actor_records'].get(actor, []):
        r = records[rid]
        details = {k: v for k, v in r['details'].items() if not current_only or (rid, k) not in fields}
        if current_only and (rid in full or r['equivalent_to'] is not None or not details):
            continue
        items.append(dict(id=rid, kind=r['kind'], details=details))
    return dict(actor=actor, items=items)


def historical_changes(before, after):
    return sorted(rid for rid, r in before['records'].items() if after['records'].get(rid) != r)


def affected_actor(e):
    return None if e['op'] == 'fact' else e['args'][int(e['op'] == 'report')]
