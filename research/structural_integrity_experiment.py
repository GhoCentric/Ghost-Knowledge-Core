"""Bounded differential probes of structural validation and traversal ordering."""
import copy
import hashlib
import itertools
import json
import sys
import types
from collections import Counter
from pathlib import Path

from research.hardening_forensics import source_for, POLICIES
from research.structural_integrity import shape_issues

HASHES = (
    '66b3587ed9f4b09ed10897ba66b95b662f84119286e1f6c2faefc34a044c11ae',
    '383c3405d79de03b9fc8d2bff6fa1a90643c4d718470bc76e46d27ee6d502898',
    '172d941a068a90b067d4112e1acb0d95e4374088cd13123ae318fb769be4751c',
    '231ced739f166550da7cbd614262192dfd3e5a7621012af0d2ebff7c76d85e55',
    '51f5c535cbcaf20a392100ff7bb498f7406bcbd8c99b2c9b7f414079e7274d6b',
    '2810fe1d0163160b4ea6bc628a969e1d4e859643a55e47317ea4c4eace605c77',
)
DELETE = object()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def candidates():
    source = Path('ghost_knowledge/core.py').read_text()
    assert len(POLICIES) == len(HASHES) == 6
    for policy, expected in zip(POLICIES, HASHES):
        text = source_for(source, policy)
        assert digest(text.encode()) == expected, policy
        module = types.ModuleType('structural_v1_' + policy)
        sys.modules[module.__name__] = module
        exec(compile(text, module.__name__, 'exec'), module.__dict__)
        yield policy, module


def chain(m):
    w = m.KnowledgeWorld()
    w.fact('f', subject='s', predicate='p', value={'x': 1})
    a = w.observe('a', 'f', details={'x': 1, 'y': [True]})
    b = w.report('a', 'b', a)
    c = w.report('b', 'c', b)
    return w, a, b, c


def correction(m):
    w = m.KnowledgeWorld()
    w.fact('f', subject='s', predicate='p', value=0)
    a = w.observe('a', 'f', details={'x': 2, 'y': 3})
    d = w.observe('d', 'f', details={'x': 2, 'y': 3})
    old = w.observe('b', 'f', details={'x': 1, 'y': 1})
    target = w.report('a', 'b', a, supersedes_fields={old: ['x']})
    eq = w.report('d', 'b', d, supersedes_fields={old: ['x']})
    return w, old, target, eq


def mutated(base, path, value):
    snapshot = copy.deepcopy(base)
    obj = snapshot
    for key in path[:-1]:
        obj = obj[key]
    if value is DELETE:
        del obj[path[-1]]
    else:
        obj[path[-1]] = copy.deepcopy(value)
    return snapshot


def corpus(m):
    w, a, b, c = chain(m)
    s = w.snapshot()
    yield 'chain_valid', 'valid', s
    yield 'empty_valid', 'valid', m.KnowledgeWorld().snapshot()
    # Exact independent-review witnesses plus missing indirect ancestor control.
    yield 'ir009_list_source', 'malformed', mutated(s, ('records', b, 'source_record'), [])
    yield 'ir009_missing_ancestor_key', 'malformed', mutated(s, ('records', a, 'source_record'), DELETE)
    yield 'f001_missing_indirect_ancestor', 'relational', mutated(s, ('records', b, 'source_record'), 'absent')
    for rid in (a, b, c):
        for field, value in s['records'][rid].items():
            path = ('records', rid, field)
            yield f'{rid}.{field}.missing', 'malformed', mutated(s, path, DELETE)
            # An array or object in an identifier/list/scalar slot is JSON-safe
            # but structurally invalid; build only independently known bad shapes.
            bad = {
                'kind': [[], {}, 9, 'unknown'],
                'actor': [[], {}, None, ''],
                'fact_ref': [[], {}, None, ''],
                'source_record': [[], {}, 9, ''],
                'source_actor': [[], {}, 9, ''],
                'details': [[], None, {}, 9],
                'supersedes': [None, {}, [None], [[]], [{}], ['']],
                'supersedes_fields': [None, [], {'x': []}, {'x': [[]]}, {'x': [{}]}, {'': ['x']}, {'x': 'x'}],
                'equivalent_to': [[], {}, 9, ''],
            }[field]
            for i, invalid in enumerate(bad):
                yield f'{rid}.{field}.bad{i}', 'malformed', mutated(s, path, invalid)
        for i, invalid in enumerate((None, [], 'record', 7)):
            yield f'{rid}.record.bad{i}', 'malformed', mutated(s, ('records', rid), invalid)
        yield f'{rid}.extra', 'malformed', mutated(s, ('records', rid, 'extra'), True)
    for field in s:
        yield f'top.{field}.missing', 'malformed', mutated(s, (field,), DELETE)
    yield 'top.extra', 'malformed', mutated(s, ('extra',), True)
    for field in ('facts', 'records', 'actor_records'):
        for i, invalid in enumerate((None, [], 'x', 7)):
            yield f'top.{field}.bad{i}', 'malformed', mutated(s, (field,), invalid)
    for field in ('subject', 'predicate', 'value', 'metadata'):
        yield f'fact.{field}.missing', 'malformed', mutated(s, ('facts', 'f', field), DELETE)
    for field in ('subject', 'predicate', 'metadata'):
        yield f'fact.{field}.bad', 'malformed', mutated(s, ('facts', 'f', field), [])
    for i, invalid in enumerate((None, {}, 'x', [[]], [{}], [None], [''])):
        yield f'actor_index.bad{i}', 'malformed', mutated(s, ('actor_records', 'a'), invalid)
    yield 'counter_negative', 'malformed', mutated(s, ('obs_counter',), -1)
    yield 'counter_list', 'malformed', mutated(s, ('report_counter',), [])
    yield 'version_list', 'malformed', mutated(s, ('snapshot_version',), [])
    yield 'version_unknown', 'malformed', mutated(s, ('snapshot_version',), 99)
    # These are intentionally not counted as settled constitutional defects.
    yield 'version_integral_float', 'typed_policy', mutated(s, ('snapshot_version',), 4.0)
    yield 'counter_bool', 'typed_policy', mutated(s, ('obs_counter',), True)
    yield 'counter_float', 'typed_policy', mutated(s, ('report_counter',), 2.0)
    # Shape-valid relational negatives must reach the underlying validator.
    for name, path, value in (
        ('missing_fact', ('records', b, 'fact_ref'), 'absent'),
        ('missing_source', ('records', c, 'source_record'), 'absent'),
        ('wrong_source_actor', ('records', c, 'source_actor'), 'a'),
        ('wrong_counter', ('report_counter',), 99),
        ('duplicate_index', ('actor_records', 'a'), [a, a]),
        ('unknown_index', ('actor_records', 'a'), ['absent']),
        ('unavailable_payload', ('records', c, 'details'), {'z': 9}),
        ('source_cycle', ('records', b, 'source_record'), c),
    ):
        yield name, 'relational', mutated(s, path, value)
    q, old, target, eq = correction(m)
    s = q.snapshot()
    yield 'correction_equivalent_valid', 'valid', s
    for name, path, value in (
        ('field_list_unhashable', ('records', target, 'supersedes_fields'), {old: [[]]}),
        ('equiv_target_missing_details', ('records', target, 'details'), DELETE),
        ('equiv_target_details_scalar', ('records', target, 'details'), 7),
        ('equiv_target_details_list', ('records', target, 'details'), [7]),
        ('equiv_target_wrong_shape', ('records', target), []),
        ('equiv_bad_ref', ('records', eq, 'equivalent_to'), []),
    ):
        yield name, 'malformed', mutated(s, path, value)
    yield 'equiv_missing_target', 'relational', mutated(s, ('records', eq, 'equivalent_to'), 'absent')
    yield 'correction_missing_target', 'relational', mutated(s, ('records', target, 'supersedes_fields'), {'absent': ['x']})


def permuted(snapshot):
    records = snapshot.get('records')
    if not isinstance(records, dict):
        yield (), snapshot
        return
    keys = tuple(records)
    # All permutations for the three-record chain; forward/reverse/rotations
    # for the larger correction fixture. Deduplicate equal permutations.
    orders = itertools.permutations(keys) if len(keys) <= 3 else (
        keys, keys[::-1], keys[1:] + keys[:1], keys[-1:] + keys[:-1])
    for order in dict.fromkeys(orders):
        q = copy.deepcopy(snapshot)
        q['records'] = {rid: q['records'][rid] for rid in order}
        yield order, q


def restore_result(m, snapshot, guarded=False):
    before = canonical(snapshot)
    order = tuple(snapshot.get('records', {})) if isinstance(snapshot.get('records'), dict) else None
    try:
        if guarded and shape_issues(snapshot):
            raise m.KnowledgeError('structural preflight')
        world = m.KnowledgeWorld.restore(snapshot)
        outcome = dict(status='accepted', exact=canonical(world.snapshot()) == before)
    except m.KnowledgeError as exc:
        outcome = dict(status='knowledge_error', error=str(exc))
    except Exception as exc:
        # Measurement only: do not reclassify implementation failures.
        outcome = dict(status='unexpected_exception', exception=type(exc).__name__, error=str(exc))
    outcome['input_unchanged'] = canonical(snapshot) == before and (
        order is None or tuple(snapshot['records']) == order)
    return outcome


def runtime_rows(m):
    specs = [
        ('observe_fact_list', 'observe', {'fact_id': []}),
        ('observe_fact_object', 'observe', {'fact_id': {}}),
        ('report_source_list', 'report', {'source_id': []}),
        ('report_source_object', 'report', {'source_id': {}}),
        ('observe_whole_nested', 'observe', {'supersedes': [[]]}),
        ('observe_field_nested', 'observe', {'supersedes_fields': {'obs_000001': [{}]}}),
        ('report_whole_nested', 'report', {'supersedes': [[]]}),
        ('report_field_nested', 'report', {'supersedes_fields': {'rep_000001': [{}]}}),
        ('observe_whole_string', 'observe', {'supersedes': 'x'}),
        ('report_field_string', 'report', {'supersedes_fields': {'rep_000001': 'x'}}),
    ]
    for name, op, overrides in specs:
        w, a, b, c = chain(m)
        before = canonical(w.snapshot())
        kwargs = dict(actor='a', fact_id='f', details={'x': 2}) if op == 'observe' else dict(speaker='a', listener='d', source_id=a)
        kwargs.update(overrides)
        try:
            getattr(w, op)(**kwargs)
            result = dict(status='accepted')
        except m.KnowledgeError as exc:
            result = dict(status='knowledge_error', error=str(exc))
        except Exception as exc:
            result = dict(status='unexpected_exception', exception=type(exc).__name__, error=str(exc))
        result['world_unchanged'] = canonical(w.snapshot()) == before
        yield dict(name=name, family='runtime', operation=op, arguments=kwargs, result=result)


def legacy_rows(m):
    w, *_ = chain(m)
    current = w.snapshot()
    for version in (1, 2, 3):
        old = copy.deepcopy(current)
        old['snapshot_version'] = version
        for record in old['records'].values():
            record.pop('supersedes_fields')
            record.pop('equivalent_to')
            if version == 1:
                record.pop('supersedes')
        before = canonical(old)
        result = restore_result(m, old)
        # Direct valid migration only; no proposed v4 guard at the legacy boundary.
        exact_migration = False
        if result['status'] == 'accepted':
            exact_migration = canonical(m.KnowledgeWorld.restore(old).snapshot()) == canonical(current)
        yield dict(name=f'legacy_{version}', family='legacy', snapshot=old, result=result,
                   normalized_exact=exact_migration, input_unchanged=canonical(old)==before)


def run(path):
    totals, witnesses = {}, {}
    raw = path.with_suffix('.jsonl')
    with raw.open('w') as f:
        for policy, m in candidates():
            counts = Counter()
            first = {}
            def write(row, labels):
                counts[row['family']] += 1
                counts.update(labels)
                for label in labels:
                    first.setdefault(label, row)
                f.write(canonical(dict(policy=policy, labels=labels, **row))+'\n')
            for name, family, base in corpus(m):
                outcomes = set()
                guards = set()
                shape_signatures = set()
                for order, snapshot in permuted(base):
                    issues = shape_issues(snapshot)
                    direct = restore_result(m, snapshot)
                    guarded = restore_result(m, snapshot, guarded=True)
                    shape_signatures.add(issues)
                    outcomes.add(direct['status'])
                    guards.add(guarded['status'])
                    labels = ['direct_'+direct['status'], 'guarded_'+guarded['status'],
                              family+'_direct_'+direct['status'], family+'_guarded_'+guarded['status']]
                    for mode, outcome in (('direct', direct), ('guarded', guarded)):
                        if outcome['status'] == 'unexpected_exception':
                            labels.append(mode+'_exception_'+outcome['exception'])
                    if name.startswith(('ir009_', 'f001_')):
                        labels.append(name+'_'+direct['status'])
                    if family in ('malformed', 'typed_policy') and not issues:
                        labels.append('model_missed_expected_shape')
                    if family in ('valid', 'relational') and issues:
                        labels.append('model_rejected_shape_control')
                    if family == 'valid' and (direct['status'] != 'accepted' or not direct.get('exact')):
                        labels.append('valid_direct_failure')
                    if family in ('valid','relational') and guarded != direct:
                        labels.append('guard_interfered_shape_valid')
                    if family in ('malformed','typed_policy') and guarded['status'] != 'knowledge_error':
                        labels.append('guard_failed_shape_rejection')
                    if family == 'relational' and direct['status'] == 'accepted':
                        labels.append('relational_accepted')
                    if family == 'malformed' and direct['status'] == 'accepted':
                        labels.append('malformed_accepted')
                    if not direct['input_unchanged'] or not guarded['input_unchanged']:
                        labels.append('restore_input_mutated')
                    write(dict(name=name, family=family, order=order, snapshot=snapshot, issues=issues,
                               direct=direct, guarded=guarded), labels)
                labels = []
                if len(outcomes)>1:
                    labels.append('direct_order_status_difference')
                if len(guards)>1:
                    labels.append('guarded_order_status_difference')
                if len(shape_signatures)>1:
                    labels.append('model_order_difference')
                write(dict(name=name, family='order_group', direct_statuses=sorted(outcomes),
                           guarded_statuses=sorted(guards), shape_signatures=sorted(shape_signatures)), labels)
            for row in runtime_rows(m):
                labels=['runtime_'+row['result']['status']]
                if row['result']['status']=='unexpected_exception':
                    labels.append('runtime_exception_'+row['result']['exception'])
                if not row['result']['world_unchanged']:
                    labels.append('runtime_state_changed')
                write(row, labels)
            for row in legacy_rows(m):
                write(row, [] if row['normalized_exact'] and row['input_unchanged'] else ['legacy_control_failure'])
            totals[policy] = dict(sorted(counts.items()))
            witnesses[policy] = first
            print(policy, canonical(totals[policy]))
    result = dict(experiment='structural_integrity_v1', rows=totals, witnesses=witnesses,
                  raw_sha256=digest(raw.read_bytes()), winner=None, production_authorized=False,
                  limitations=['Finite decoded JSON domain; no custom mappings, cyclic Python objects, raw JSON parsing, resource exhaustion or arbitrary nesting.',
                               'Shape guard is an isolated v4 wrapper, not a production patch or relational validator.',
                               'Version/counter numeric representation is prospective; legacy controls bypass the v4 guard.',
                               'Only record-map insertion order varies; actor-index chronology is preserved.',
                               'Runtime probes measure existing public errors and atomicity, not a proposed runtime fix.'])
    path.write_text(json.dumps(result, sort_keys=True, indent=2)+'\n')


if __name__ == '__main__':
    run(Path(sys.argv[1]))
