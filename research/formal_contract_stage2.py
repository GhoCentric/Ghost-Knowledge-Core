"""Finite semantic model; no production or competitor imports."""
from collections import Counter
from itertools import product, permutations
from research.formal_contract_stage1 import violations as stage1_violations


def record(actor, kind='observation', value=1, source=None, speaker=None, fact='f'):
    return dict(actor=actor, kind=kind, details={'x': value, 'y': 1},
                source_record=source, source_actor=speaker, fact_ref=fact,
                supersedes=[], supersedes_fields={}, equivalent_to=None)


def snapshot(records):
    index = {}
    for rid, rec in records.items():
        index.setdefault(rec['actor'], []).append(rid)
    return dict(snapshot_version=4, records=records, actor_records=index,
                facts={f: dict(subject='player', predicate='identity', value=f, metadata={}) for f in ('f', 'g')},
                obs_counter=sum(r['kind'] == 'observation' for r in records.values()),
                report_counter=sum(r['kind'] == 'report' for r in records.values()))


def correction_edges(records):
    whole = [(old, rid) for rid, r in records.items() for old in r['supersedes']]
    fields = [(old, field, rid) for rid, r in records.items()
              for old, names in r['supersedes_fields'].items() for field in names]
    return whole, fields


def violations(state):
    bad = set(stage1_violations(state))
    records = state['records']
    whole, fields = correction_edges(records)
    counts = Counter(old for old, _ in whole)
    if any(n > 1 for n in counts.values()):
        bad.add('WHOLE_DUPLICATE')
    if any(old == rid for old, rid in whole):
        bad.add('WHOLE_SELF')
    # Relational closure; cycles are reported even when another edge is illegal.
    reach = set(whole)
    for _ in records:
        reach |= {(a, d) for a, b in reach for c, d in reach if b == c}
    if any(a == b for a, b in reach):
        bad.add('WHOLE_CYCLE')
    if any(n > 1 for n in Counter((old, field) for old, field, _ in fields).values()):
        bad.add('FIELD_DUPLICATE')
    if any(old == rid for old, _, rid in fields):
        bad.add('FIELD_SELF')
    if any(old in counts for old, _, _ in fields):
        bad.add('WHOLE_FIELD_OVERLAP')
    if any(old in records and field not in records[old]['details'] for old, field, _ in fields):
        bad.add('FIELD_MISSING')
    for rid, r in records.items():
        target = r['equivalent_to']
        if target is None:
            continue
        if r['kind'] != 'report':
            bad.add('EQUIV_KIND')
        if target == rid or target not in records:
            bad.add('EQUIV_TARGET')
        else:
            t = records[target]
            if (r['actor'], r['fact_ref']) != (t['actor'], t['fact_ref']):
                bad.add('EQUIV_LINEAGE')
            if t['equivalent_to'] is not None:
                bad.add('EQUIV_CHAIN')
            if r['details'] != t['details']:
                bad.add('EQUIV_PAYLOAD')
    return sorted(bad)


O = 'obs_000001'
P = 'rep_000001'
Q = 'rep_000002'


def provenance_cases():
    # Numeric model: 0=root, 1/2=reports, 3=missing. Expected labels use
    # bounded walks on indices, independently of the dictionary checker.
    ids = (O, P, Q, 'absent')
    for parents, owners, facts, values in product(product(range(4), repeat=2),
            product(('a', 'b'), ('b', 'c')), product(('f', 'g'), repeat=2),
            product((1, 2), repeat=2)):
        a = ('a',) + owners
        f = ('f',) + facts
        v = (1,) + values
        links = (3,) + parents
        recs = {O: record('a')}
        bad = set()
        for i in (1, 2):
            p = links[i]
            recs[ids[i]] = record(a[i], 'report', v[i], ids[p], a[p] if p < 3 else 'a', f[i])
            if p == 3:
                bad.add('SOURCE')
            else:
                if f[i] != f[p]:
                    bad.add('LINEAGE')
                if v[i] != v[p]:
                    bad.add('PAYLOAD')
            # Three records: a fourth visited node necessarily repeats.
            walk = [i]
            while True:
                nxt = links[walk[-1]]
                if nxt == 3:
                    break
                if nxt in walk:
                    bad.add('RECORD_CYCLE')
                    break
                walk.append(nxt)
            if len({a[j] for j in walk}) != len(walk):
                bad.add('ACTOR_REPEAT')
        name = f'provenance:{parents}:{owners}:{facts}:{values}'
        yield name, snapshot(recs), sorted(bad)


def correction_cases():
    ids = (O, 'obs_000002', 'obs_000003')
    choices = ((None, None),) + tuple(product(('whole', 'x', 'y', 'z'), range(3)))
    for selections in product(choices, repeat=3):
        recs = {rid: record('a', value=i+1) for i, rid in enumerate(ids)}
        bad = set()
        for i, (mode, target) in enumerate(selections):
            if mode == 'whole':
                recs[ids[i]]['supersedes'] = [ids[target]]
                if i == target:
                    bad.add('WHOLE_SELF')
            elif mode is not None:
                recs[ids[i]]['supersedes_fields'] = {ids[target]: [mode]}
                if i == target:
                    bad.add('FIELD_SELF')
                if mode == 'z':
                    bad.add('FIELD_MISSING')
        w = [t for m, t in selections if m == 'whole']
        p = [(m, t) for m, t in selections if m not in (None, 'whole')]
        if len(w) != len(set(w)):
            bad.add('WHOLE_DUPLICATE')
        if len(p) != len(set(p)):
            bad.add('FIELD_DUPLICATE')
        if set(w) & {t for _, t in p}:
            bad.add('WHOLE_FIELD_OVERLAP')
        # Independent cycle criterion: enumerate simple cycles of length 1..3.
        if any(all(selections[i] == ('whole', j) for i, j in zip(c, c[1:] + c[:1]))
               for n in (1, 2, 3) for c in permutations(range(3), n)):
            bad.add('WHOLE_CYCLE')
        yield f'correction:{selections}', snapshot(recs), sorted(bad)


def equivalence_cases():
    ids = (O, 'obs_000002', P, Q, 'absent')
    for targets, owners, values, facts in product(product((None, 0, 1, 2, 3, 4), repeat=2),
            product(('b', 'c'), repeat=2), product((1, 2), repeat=2),
            product(('f', 'g'), repeat=2)):
        a = ('a', 'd') + owners
        v = values + values
        f = facts + facts
        recs = {ids[i]: record(a[i], value=v[i], fact=f[i]) for i in (0, 1)}
        bad = set()
        for i in (2, 3):
            t = targets[i-2]
            recs[ids[i]] = record(a[i], 'report', v[i], ids[i-2], a[i-2], f[i])
            if t is not None:
                recs[ids[i]]['equivalent_to'] = ids[t]
                if t in (i, 4):
                    bad.add('EQUIV_TARGET')
                else:
                    if (a[i], f[i]) != (a[t], f[t]):
                        bad.add('EQUIV_LINEAGE')
                    if t >= 2 and targets[t-2] is not None:
                        bad.add('EQUIV_CHAIN')
                    if v[i] != v[t]:
                        bad.add('EQUIV_PAYLOAD')
        yield f'equivalence:{targets}:{owners}:{values}:{facts}', snapshot(recs), sorted(bad)


def cases():
    yield from provenance_cases()
    yield from correction_cases()
    yield from equivalence_cases()
    s = snapshot({O: record('a')})
    s['records'][O]['equivalent_to'] = O
    yield 'equivalence:observation', s, ['EQUIV_KIND', 'EQUIV_TARGET']
