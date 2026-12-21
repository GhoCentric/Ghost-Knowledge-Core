"""Finite candidate qualification. All raw results and residual failures retained."""
import json
import sys
from collections import Counter
from pathlib import Path
from research.targeted_repair import candidate_module
from research.integrated_qualification_experiment import (
    modules, structural, runtime, correction, migration, gameplay, retention)
from research.final_contract_experiment import payload_evidence, delivery_evidence, migration_evidence
from research.final_contract import correction_witness
from research.semantic_integrity_experiment import world
from research.structural_integrity_experiment import canonical, digest, restore_result
from research.chronology_integrity_v2_experiment import run as chronology_run
from research.runtime_boundary_experiment import metrics
from research.migration_integrity_experiment import RELEASE_SHA, load, restore

PRIOR='research/final_contract_adjudication_v1_result.json'
NAME='targeted_restrict_graph'


def payload_checks(m):
    for row in payload_evidence(m):
        w=world(m)
        rid=w.observe('a','f',details=row['source'])
        before=canonical(w.snapshot())
        try:
            report=w.report('a','b',rid,details=row['request'])
            state=w.snapshot()
            actual=state['records'][report]['details']
            actual_exact=canonical(actual)==canonical(row['request'])
            restored=m.KnowledgeWorld.restore(json.loads(canonical(state)))
            retry=restored.report('a','b',rid,details=row['request'])
            atomic=actual_exact and retry==report and canonical(restored.snapshot())==canonical(state)
        except m.KnowledgeError:
            atomic=canonical(w.snapshot())==before and not row['expected_admit']
        row['passed']=bool(row['runtime_accepted']==row['restore_accepted']==row['expected_admit']
                           and row['view_actual']==row['view_expected']
                           and (not row['restore_accepted'] or row['restore_exact']) and atomic)
        row['atomic_representation_and_retry']=atomic
        yield row


def delivery_checks(m,control):
    old=list(delivery_evidence(control))
    new=list(delivery_evidence(m))
    assert len(old)==len(new)==28
    for a,b in zip(old,new):
        assert a['family']==b['family']
        f=b['family']
        if f=='equivalence':
            assert canonical(a['snapshot'])==canonical(b['snapshot'])
            expected=a['restore']['accepted'] and b['necessary_witness']
            b['passed']=b['restore']['accepted']==expected and (not expected or b['restore']['value'])
        elif f=='delivery_identity':
            b['passed']=b['equivalent_id']!=b['plain_id'] and not b['unchanged']
        else:
            # Exact semantics of distinct redundant request subsets remain
            # explicitly pending. Preserve evidence, do not call a collapse fixed.
            b['passed']=all(h['id'] for h in b['histories'])
        yield b


def delivery_order(m,release,plain_first):
    w=world(m)
    a=w.observe('a','f',details={'x':1})
    c=w.observe('c','f',details={'x':1.0})
    old=w.observe('b','f',details={'x':0})
    target=w.report('a','b',a,supersedes_fields={old:['x']})
    def plain(state):
        return state.report('c','b',c)
    def equivalent(state):
        return state.report('c','b',c,supersedes_fields={old:['x']})
    if plain_first:
        p=plain(w); q=equivalent(w)
    else:
        q=equivalent(w); p=plain(w)
    s=w.snapshot()
    restarted=m.KnowledgeWorld.restore(json.loads(canonical(s)))
    old_world,down=restore(release,s)
    old_plain=plain(old_world) if old_world is not None else None
    return dict(family='delivery_order',plain_first=plain_first,plain_id=p,equivalent_id=q,
                candidate_snapshot=s,release_restore=down,release_plain_retry=old_plain,
                release_continuation_diff=old_plain!=p,
                passed=p!=q and s['records'][q]['equivalent_to']==target
                    and s['records'][p]['equivalent_to'] is None
                    and plain(restarted)==p and equivalent(restarted)==q
                    and canonical(restarted.snapshot())==canonical(s))


def report_retry_controls(m):
    for a,b in [(1,1.0),(0,-0.0),(True,1),(False,0),([1],[1.0]),([True],[1]),
                ({'x':1},{'x':1.0}),({'x':True},{'x':1})]:
        from research.final_contract import projection
        w=world(m); rid=w.observe('a','f',details={'x':a})
        first=w.report('a','b',rid)
        before=canonical(w.snapshot())
        expected=projection({'x':b},{'x':a})
        try:
            retry=w.report('a','b',rid,details={'x':b})
            status='accepted'
        except m.KnowledgeError:
            retry=None; status='knowledge_error'
        same=canonical(w.snapshot())==before
        yield dict(family='typed_retry',source=a,request=b,expected=expected,status=status,
                   passed=same and (retry==first if expected else status=='knowledge_error'))


def summarize(rows):
    counts=Counter()
    for r in rows:
        f=r['family']; counts[f]+=1
        if 'passed' in r and not r['passed']: counts[f+'_failure']+=1
        if f=='payload':
            for kind in ('runtime','restore'):
                if r[kind+'_accepted']!=r['expected_admit']: counts[kind+'_contract_difference']+=1
            if r['view_expected']!=r['view_actual']: counts['view_contract_difference']+=1
        if f=='equivalence' and r['restore']['accepted'] and not r['necessary_witness']:
            counts['accepted_without_local_witness']+=1
        if f=='delivery_identity' and r['equivalent_id']==r['plain_id']: counts['plain_equivalent_collision']+=1
        if f=='collision' and r['distinct_snapshots']<r['distinct_requests']: counts['collapsed_redundant_requests']+=1
        if f=='delivery_order' and r['release_continuation_diff']: counts['release_delivery_continuation_difference']+=1
        if f=='release_save': counts['release_save_'+r['candidate_restore']['status']]+=1
    return dict(sorted(counts.items()))


def run(out,release_path,candidate_path):
    base=Path('ghost_knowledge/core.py').read_text()
    prior=json.loads(Path(PRIOR).read_text())
    assert prior['selected_target']=='restrict_graph' and not prior['production_authorized']
    assert prior['counts']['runtime_contract_difference']==44 and prior['counts']['view_contract_difference']==42
    frozen,mods,_=modules(base)
    control=mods['restrict_graph']
    m=candidate_module(base,candidate_path)
    release_text=release_path.read_text()
    assert digest(release_text.encode())==RELEASE_SHA
    release=load(release_text,'targeted_release')
    res=prior['residual']['snapshot']
    rows=[]
    for group in (structural(m,frozen['restrict']),runtime(m,frozen['restrict']),correction(m,'restrict'),
                  payload_checks(m),delivery_checks(m,control),migration(m,release,NAME),
                  migration_evidence(m,release),(gameplay(m,'restrict'),),retention(m),report_retry_controls(m),
                  (delivery_order(m,release,x) for x in (False,True))):
        rows.extend(group)
    result=restore_result(m,res)
    rows.append(dict(family='residual',snapshot=res,restore=result,
                     passed=result['status']=='knowledge_error' and result['input_unchanged']))
    raw=out.with_suffix('.jsonl')
    raw.write_text(''.join(canonical(r)+'\n' for r in rows))
    counts=summarize(rows)
    print('TARGETED_COUNTS='+canonical(counts),flush=True)
    chrono=chronology_run(dict(baseline=frozen['baseline'],targeted=m),str(out.with_suffix('.chronology.json')))
    bad=[r for r in rows if r.get('passed') is False]
    migration_rows=[r for r in rows if r['family']=='migration']
    # Compatibility losses are explicit evidence, not automatically repairs.
    migration_violations=[]
    for row in migration_rows:
        if row['group']!='matrix':
            continue
        for k in ('upgrade','rollback'):
            d=row[k]
            if d is not None and (d['status']=='unexpected_exception' or not d['input_unchanged']
                                  or (d['status']=='accepted' and not d['exact'])):
                migration_violations.append(row)
        if row['continued'] is not None and not (row['continued']['exact'] and row['continued']['retry_exact']):
            migration_violations.append(row)
        if any(row.get(k) is False for k in ('upgrade_views_exact','rollback_views_exact')):
            migration_violations.append(row)
    c=chrono['rows']['targeted']['counts']
    chronology_clean=all(c[k]==0 for k in ('reachable_restore_reject','feasible_accepted_unreachable',
                                           'reachable_continuation_failure','reachable_graph_reject','unexpected_exception'))
    result=dict(experiment='targeted_repair_qualification_v1',selected_target=NAME,counts=counts,
                candidate_metrics=metrics(candidate_path.read_text()),
                dependency_metrics={path:metrics(Path(path).read_text()) for path in (
                    'research/targeted_repair.py','research/integrated_qualification.py',
                    'research/structural_integrity.py','research/chronology_integrity_v2.py')},
                prior_sha256=digest(Path(PRIOR).read_bytes()),raw_sha256=digest(raw.read_bytes()),
                chronology=chrono,assertion_failure_count=len(bad),first_failures=bad[:10],
                compatibility_anomaly_count=len(migration_violations),compatibility_anomalies=migration_violations[:10],
                migration_rejections=[r for r in rows if r['family'] in ('release_save','legacy_semantic')
                                      and r['candidate_restore']['status']!='accepted'],
                rollback_delivery=[r for r in rows if r['family']=='delivery_order'],
                targeted_gate=not bad and chronology_clean and not migration_violations,
                winner=None,production_authorized=False,
                outstanding=['redundant request identity granularity','save version and legacy migration policy',
                             'rollback semantic compatibility','measured budgets and independent review'])
    out.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print('TARGETED_ASSERTION_FAILURES='+str(len(bad)))
    print('TARGETED_CHRONOLOGY_CLEAN='+str(chronology_clean))
    print('COMPATIBILITY_ANOMALIES='+str(len(migration_violations)))
    print('TARGETED_GATE='+('PASS' if result['targeted_gate'] else 'FAIL'))


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
