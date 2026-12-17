"""Deterministic finite adjudication; never edits candidate source on disk."""
import hashlib
import json
import sys
import types
from collections import Counter
from pathlib import Path
from itertools import product
from research.chronology_integrity import (IDS, CHOICES, cases, snapshot,
    legal_coordinates, local_backward, order_feasible, brute_feasible)
from research.hardening_forensics import POLICIES, source_for
from research.formal_contract_stage3 import cases as traces
from research.hardening_adjudication import expected_event

ROOT = Path(__file__).resolve().parents[1]


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def load_candidate(source, policy):
    name = '_chronology_' + policy
    module = types.ModuleType(name)
    sys.modules[name] = module
    exec(compile(source, name, 'exec'), module.__dict__)
    return module.KnowledgeWorld, module.KnowledgeError


def adjudicate(policy, World, Error, stream=None):
    align = policy in ('align', 'align_only')
    counts = Counter()
    witnesses = {}
    evidence = hashlib.sha256()
    def record(row, issue=None):
        line = canonical(row)+'\n'
        evidence.update(line.encode())
        if stream is not None:
            stream.write(line)
        if issue:
            counts[issue] += 1
            witnesses.setdefault(issue, row)

    # Independently enumerate all three-event public observation histories,
    # including rejected attempts. Compare normal and restart-after-every-event.
    reachable = set()
    for choices in product(CHOICES, repeat=3):
        worlds = [World(), World()]
        for w in worlds:
            w.fact('f', subject='s', predicate='p', value='truth')
        complete = True
        restart_ok = True
        for i, (mode, target) in enumerate(choices, 1):
            kw = {'details': {'x': i, 'y': 1}}
            if mode == 'whole':
                kw['supersedes'] = [target]
            elif mode in ('x', 'y'):
                kw['supersedes_fields'] = {target: [mode]}
            outcomes = []
            for j, w in enumerate(worlds):
                if j == 1 and not restart_ok:
                    continue
                before = canonical(w.snapshot())
                try:
                    rid = w.observe('a', 'f', **kw)
                    outcomes.append(('accept', rid, canonical(w.snapshot())))
                except Error:
                    assert canonical(w.snapshot()) == before, 'non-atomic rejection'
                    outcomes.append(('reject', None, before))
            if outcomes[0][0] == 'reject':
                complete = False
            if restart_ok:
                if outcomes[0] != outcomes[1]:
                    record({'choices': choices, 'step': i, 'outcomes': outcomes}, 'continuation_divergence')
                try:
                    worlds[1] = World.restore(json.loads(outcomes[1][2]))
                except Error as exc:
                    restart_ok = False
                    record({'choices': choices, 'step': i, 'snapshot': json.loads(outcomes[1][2]), 'reason': str(exc)}, 'runtime_restore_reject')
                else:
                    assert canonical(worlds[1].snapshot()) == outcomes[1][2]
                    counts['continuation_restores'] += 1
            record(dict(domain='public_observation',choices=choices,step=i,outcomes=outcomes,restart_ok=restart_ok))
            counts['runtime_steps'] += 1
        if complete:
            reachable.add(digest(worlds[0].snapshot()))
        counts['runtime_traces'] += 1
    counts['reachable_complete_states'] = len(reachable)
    # All 6,000 snapshots; every label compared with actual reachability in
    # the specified three-successful-observation domain, not universal history.
    for choices, order in cases():
        s = snapshot(choices, order)
        legal = legal_coordinates(choices, order, align)
        local = local_backward(s)
        feasible = order_feasible(s)
        assert feasible == brute_feasible(s)
        reached = digest(s) in reachable
        try:
            restored = World.restore(s)
        except Error:
            accepted = False
        else:
            accepted = True
            assert canonical(restored.snapshot()) == canonical(s)
        counts['snapshot_cases'] += 1
        for key, cond in [('coordinate_valid', legal), ('restore_accept', accepted),
                          ('local_filtered_accept', accepted and local),
                          ('global_filtered_accept', accepted and feasible),
                          ('reachable_restore_reject', reached and not accepted),
                          ('reachable_after_global_filter', reached and accepted and feasible)]:
            counts[key] += int(cond)
        row = dict(choices=choices, order=order, state=s, legal=legal, reached=reached,
                   accepted=accepted, local=local, feasible=feasible)
        record(row)
        for key, cond in [('restore_accept_not_reached', accepted and not reached),
                          ('local_accept_not_reached', accepted and local and not reached),
                          ('global_accept_not_reached', accepted and feasible and not reached),
                          ('coordinate_runtime_difference', legal != reached),
                          ('global_filter_reachable_reject', reached and not feasible)]:
            if cond:
                counts[key] += 1
                witnesses.setdefault(key, row)
    # Cross-actor order: two valid observations and two independent reports;
    # reverse actor-local order to conflict with global per-kind counter order.
    w = World(); w.fact('f', subject='s', predicate='p', value='truth')
    a = w.observe('a', 'f', details={'x': 1})
    b = w.observe('b', 'f', details={'x': 1})
    r1 = w.report('a', 'b', a)
    r2 = w.report('b', 'a', b)
    cross = w.snapshot()
    for label, orders in [('valid', {'a':[a,r2],'b':[b,r1]}),
                          ('cross_actor_cycle', {'a':[r2,a],'b':[r1,b]}),
                          ('alternate_feasible_order', {'a':[a,r2],'b':[r1,b]})]:
        s = json.loads(canonical(cross)); s['actor_records'] = orders
        feasible = order_feasible(s)
        assert feasible == brute_feasible(s)
        try:
            World.restore(s)
        except Error:
            accepted = False
        else:
            accepted = True
        counts['cross_cases'] += 1
        counts['cross_restore_accept'] += int(accepted)
        counts['cross_infeasible_accepted'] += int(accepted and not feasible)
        row = dict(label=label,state=s,accepted=accepted,local=local_backward(s),feasible=feasible)
        record(row)
        witnesses['cross_'+label] = row
    # Existing public traces: compare actual uninterrupted and restored worlds
    # on every prefix, then continue on the restored world where possible.
    for name, events in traces():
        normal, restarted = World(), World()
        for i, event in enumerate(events):
            e = expected_event(name, i, event, 'align' if align else 'restrict')
            outcomes = []
            for w in (normal, restarted):
                before = canonical(w.snapshot())
                try:
                    ret = getattr(w, e['op'])(*e['args'], **e['kwargs'])
                except Error:
                    assert canonical(w.snapshot()) == before
                    ret = None
                outcomes.append((ret,canonical(w.snapshot())))
            record(dict(domain='prior_trace',case=name,step=i,event=e,outcomes=outcomes))
            counts['prior_trace_steps'] += 1
            if outcomes[0] != outcomes[1]:
                record(dict(case=name,step=i,event=e,outcomes=outcomes), 'prior_continuation_difference')
                break
            try:
                restarted = World.restore(json.loads(outcomes[1][1]))
            except Error as exc:
                record(dict(case=name,step=i,event=e,state=json.loads(outcomes[1][1]),reason=str(exc)), 'prior_trace_restore_reject')
                counts['prior_unexecuted_suffix'] += len(events)-i-1
                break
            assert canonical(restarted.snapshot()) == outcomes[1][1]
    return dict(policy=policy,counts=dict(sorted(counts.items())),representatives=witnesses,evidence_sha256=evidence.hexdigest())


def main():
    source = (ROOT/'ghost_knowledge/core.py').read_text()
    frozen = json.loads((ROOT/'research/hardening_qualification_v3_result.json').read_text())
    expected = {r['policy']:r['source_sha256'] for r in frozen['candidates']}
    results = []
    evidence_dir = Path(sys.argv[2])
    evidence_dir.mkdir(parents=True, exist_ok=True)
    for policy in POLICIES:
        candidate = source_for(source, policy)
        assert hashlib.sha256(candidate.encode()).hexdigest() == expected[policy]
        world, error = load_candidate(candidate,policy)
        with (evidence_dir/(policy+'.jsonl')).open('w',encoding='utf-8') as stream:
            row = adjudicate(policy,world,error,stream)
        assert row == adjudicate(policy,world,error), 'nondeterministic evidence'
        assert hashlib.sha256((evidence_dir/(policy+'.jsonl')).read_bytes()).hexdigest() == row['evidence_sha256']
        results.append(row)
        print('CHRONOLOGY='+canonical(dict(policy=policy,counts=row['counts'],evidence_sha256=row['evidence_sha256'])),flush=True)
    print('DETERMINISTIC_REPEAT=PASS NO_WINNER_GATE=PASS')
    Path(sys.argv[1]).write_text(json.dumps(dict(experiment='chronology_integrity_v1',scope='three-observation bounded histories; necessary order only; original trace continuation',candidates=results,winner='NONE',production_authorized=False),indent=2,sort_keys=True)+'\n')


if __name__ == '__main__':
    main()
