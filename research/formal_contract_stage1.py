"""Research-only predicates on well-shaped v4 semantic snapshots.

No production or competitor imports. Schema validation is outside this domain.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from itertools import product


def subset(payload, source):
    return all(
        key in source and (
            isinstance(source[key], dict) and subset(value, source[key])
            if isinstance(value, dict) else value == source[key]
        )
        for key, value in payload.items()
    )


def violations(state):
    """Return all violated selected obligations, not the first rejection."""
    records = state['records']
    owners = Counter((rid, actor) for actor, ids in state['actor_records'].items() for rid in ids)
    expected = Counter((rid, r['actor']) for rid, r in records.items())
    bad = set()
    if owners != expected:
        bad.add('OWN')
    for rid, r in records.items():
        if r['fact_ref'] not in state['facts']:
            bad.add('FACT')
        if r['kind'] == 'observation':
            if (r['source_record'], r['source_actor']) != (None, None):
                bad.add('OBS')
        else:
            source = records.get(r['source_record'])
            if source is None:
                bad.add('SOURCE')
            else:
                if source['actor'] != r['source_actor']:
                    bad.add('SPEAKER')
                if source['fact_ref'] != r['fact_ref']:
                    bad.add('LINEAGE')
                if not subset(r['details'], source['details']):
                    bad.add('PAYLOAD')
            seen = set()
            actors = set()
            cursor = rid
            while cursor in records:
                node = records[cursor]
                if cursor in seen:
                    bad.add('RECORD_CYCLE')
                    break
                if node['actor'] in actors:
                    bad.add('ACTOR_REPEAT')
                seen.add(cursor)
                actors.add(node['actor'])
                cursor = node['source_record']
        for target in list(r['supersedes']) + list(r['supersedes_fields']):
            old = records.get(target)
            if old is None:
                bad.add('CORRECTION_TARGET')
            else:
                if old['actor'] != r['actor']:
                    bad.add('CORRECTION_OWNER')
                if old['fact_ref'] != r['fact_ref']:
                    bad.add('CORRECTION_FACT')
    return sorted(bad)


def fixture():
    fact = {'subject': 'player', 'predicate': 'identity', 'value': 'truth', 'metadata': {}}
    def record(actor, kind, details, source=None, speaker=None, fact_ref='f'):
        return dict(actor=actor, kind=kind, details=details, source_record=source,
                    source_actor=speaker, fact_ref=fact_ref, supersedes=[],
                    supersedes_fields={}, equivalent_to=None)
    return dict(snapshot_version=4, facts={'f': fact, 'g': deepcopy(fact)},
                records={'obs_000001': record('a', 'observation', {'x': 1, 'y': 2}),
                         'rep_000001': record('b', 'report', {'x': 1}, 'obs_000001', 'a'),
                         'obs_000002': record('c', 'observation', {'x': 1})},
                actor_records={'a': ['obs_000001'], 'b': ['rep_000001'], 'c': ['obs_000002']},
                obs_counter=2, report_counter=1)


def cases():
    """Independent expected labels: Cartesian finite domain plus named witnesses."""
    rows = []
    for owner, speaker, fact, value in product(('a', 'b'), ('a', 'c'), ('f', 'g'), (1, 2)):
        state = fixture()
        r = state['records']['rep_000001']
        r.update(actor=owner, source_actor=speaker, fact_ref=fact, details={'x': value})
        state['actor_records']['b'].remove('rep_000001')
        state['actor_records'][owner].append('rep_000001')
        expected = sorted(code for condition, code in (
            (owner == 'a', 'ACTOR_REPEAT'), (speaker == 'c', 'SPEAKER'),
            (fact == 'g', 'LINEAGE'), (value == 2, 'PAYLOAD')) if condition)
        rows.append((f'grid:{owner}:{speaker}:{fact}:{value}', state, expected))
    for name, changes, expected in (
        ('missing_fact', {'fact_ref': 'absent'}, ['FACT']),
        ('observation_provenance', {'source_actor': 'b'}, ['OBS']),
        ('correction_owner', {'supersedes': ['obs_000001']}, ['CORRECTION_OWNER']),
        ('correction_missing', {'supersedes_fields': {'absent': ['x']}}, ['CORRECTION_TARGET']),
        ('correction_fact', {'fact_ref': 'g', 'supersedes': ['obs_000002']}, ['CORRECTION_FACT']),
    ):
        state = fixture()
        if name == 'correction_fact':
            old = deepcopy(state['records']['obs_000002'])
            state['records']['obs_000003'] = old
            state['actor_records']['c'].append('obs_000003')
            state['obs_counter'] = 3
            state['records']['obs_000003'].update(changes)
        else:
            state['records']['obs_000002'].update(changes)
        rows.append((name, state, expected))
    state = fixture()
    state['actor_records']['c'].clear()
    rows.append(('missing_owner', state, ['OWN']))
    state = fixture()
    state['records']['rep_000001']['source_record'] = 'absent'
    rows.append(('missing_source', state, ['SOURCE']))
    state = fixture()
    r = state['records']['rep_000001']
    r.update(source_record='rep_000002', source_actor='c')
    state['records']['rep_000002'] = dict(r, actor='c', source_record='rep_000001', source_actor='b')
    state['actor_records']['c'].append('rep_000002')
    state['report_counter'] = 2
    rows.append(('record_cycle', state, ['RECORD_CYCLE']))
    return rows
