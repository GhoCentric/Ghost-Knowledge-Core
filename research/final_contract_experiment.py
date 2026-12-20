"""Evaluate the chosen prospective contract against unmodified research candidates."""
import json
import sys
from collections import Counter
from pathlib import Path
from research.final_contract import typed_equal, projection, correction_witness
from research.integrated_qualification_experiment import modules
from research.semantic_integrity_experiment import payload_rows, equivalence_rows, world
from research.structural_integrity_experiment import canonical, digest, restore_result
from research.migration_integrity_experiment import RELEASE_SHA, load, emit, save, restore, SCENARIOS
from research.chronology_integrity_v2 import edges, feasible

PREVIOUS='research/integrated_candidate_qualification_v1_result.json'
# Only Restrict Graph is assessed against the chosen contract. Align remains
# a preserved historical comparator, not a competing release candidate.
CANDIDATE='restrict_graph'


def payload_evidence(m):
    for row in payload_rows(m):
        expected=projection(row['request'],row['source'])
        w=world(m)
        w.observe('a','f',details=row['source'])
        query=row['request']['x']
        # Preserve existing API: None means key existence, not explicit null.
        expected_query=query is None or typed_equal(row['source']['x'],query)
        view=w.view('a')
        yield dict(family='payload',shape=row['shape'],source=row['source'],request=row['request'],
                   expected_admit=expected,runtime_accepted=row['runtime']['accepted'],
                   restore_accepted=row['restore']['accepted'],strict_expected=row['strict_subset'],
                   restore_exact=row['restore'].get('value'),view_expected=expected_query,
                   view_actual=view.has('x',query))


def delivery_evidence(m):
    for row in equivalence_rows(m):
        family=row['family']
        if family=='equivalence':
            s=row['snapshot']
            necessary=all(correction_witness(s,rid) for rid in s['records'])
            yield dict(row,necessary_witness=necessary)
        else:
            yield row


def residual_evidence(m,prior):
    s=prior['chronology']['witnesses'][CANDIDATE]['feasible_accepted_unreachable']
    yield dict(family='residual',snapshot=s,graph_feasible=feasible(s['records'],set().union(*edges(s).values())),
               witness_by_record={rid:correction_witness(s,rid) for rid in s['records']},
               restore=restore_result(m,s),historical_bounded_replay='unreached')


def migration_evidence(m,release):
    for scenario in SCENARIOS:
        w,events=emit(release,scenario)
        s=save(w)
        _,outcome=restore(m,s)
        yield dict(family='release_save',scenario=scenario,snapshot=s,release_operations=events,
                   candidate_restore=outcome,snapshot_sha256=digest(canonical(s).encode()))
    # A genuine v4 save from the released code can include a typed semantic
    # violation. Record the compatibility exposure; never silently rewrite it.
    w=world(release)
    rid=w.observe('a','f',details={'x':True})
    w.report('a','b',rid,details={'x':1})
    s=save(w)
    _,outcome=restore(m,s)
    yield dict(family='legacy_semantic',snapshot=s,candidate_restore=outcome,
               proposed_admit=projection({'x':1},{'x':True}),source='actual v0.0.12 code')


def summarize(rows):
    totals=Counter()
    for r in rows:
        f=r['family']; totals[f]+=1
        if f=='payload':
            for k in ('runtime','restore'):
                if r[k+'_accepted']!=r['expected_admit']: totals[k+'_contract_difference']+=1
            if r['expected_admit'] and not r['strict_expected']: totals['numeric_representation_allowed']+=1
            if r['view_expected']!=r['view_actual']: totals['view_contract_difference']+=1
            if r['restore_accepted'] and not r['restore_exact']: totals['restore_exact_failure']+=1
        elif f=='equivalence':
            if r['restore']['accepted'] and not r['necessary_witness']: totals['accepted_without_local_witness']+=1
        elif f=='collision':
            if r['distinct_snapshots']<r['distinct_requests']: totals['collapsed_redundant_requests']+=1
        elif f=='delivery_identity':
            if r['equivalent_id']==r['plain_id']: totals['plain_equivalent_collision']+=1
        elif f=='release_save':
            totals['release_save_'+r['candidate_restore']['status']]+=1
    return dict(sorted(totals.items()))


def run(output,release_path):
    prior=json.loads(Path(PREVIOUS).read_text())
    assert prior['winner'] is None and not prior['production_authorized']
    assert prior['chronology']['rows'][CANDIDATE]['counts']['reachable_restore_reject']==0
    assert prior['chronology']['rows'][CANDIDATE]['counts']['feasible_accepted_unreachable']==1
    assert prior['chronology']['rows'][CANDIDATE]['counts']['restore_accept']==54
    assert prior['deployments'][CANDIDATE]['rollback_release']['status']=='accepted'
    assert prior['deployments']['align_graph']['rollback_release']['status']=='knowledge_error'
    _,integrated,metrics=modules(Path('ghost_knowledge/core.py').read_text())
    m=integrated[CANDIDATE]
    release_text=release_path.read_text()
    assert digest(release_text.encode())==RELEASE_SHA
    release=load(release_text,'adjudication_release')
    rows=list(payload_evidence(m))+list(delivery_evidence(m))+list(residual_evidence(m,prior))+list(migration_evidence(m,release))
    assert len(rows)==811
    counts=summarize(rows)
    # Historical reproduction, not a claim that the failures are fixed.
    assert counts['runtime_contract_difference']==counts['restore_contract_difference']==44
    assert counts['numeric_representation_allowed']==24
    assert counts['accepted_without_local_witness']==4
    assert counts['plain_equivalent_collision']==2
    assert counts['release_save_accepted']==12 and counts['release_save_knowledge_error']==1
    assert not counts.get('restore_exact_failure',0)
    residual=next(r for r in rows if r['family']=='residual')
    assert residual['graph_feasible'] and residual['restore']['status']=='accepted'
    assert sum(not v for v in residual['witness_by_record'].values())==1
    bad_save=next(r for r in rows if r['family']=='legacy_semantic')
    assert bad_save['candidate_restore']['status']=='accepted' and not bad_save['proposed_admit']
    raw=output.with_suffix('.jsonl')
    raw.write_text(''.join(canonical(r)+'\n' for r in rows))
    result=dict(experiment='final_contract_adjudication_v1',selected_target=CANDIDATE,
                selection_basis='owner agreed Restrict first and recommendations; prospective research target only',
                future_align='preserve; only consider after actual product evidence and separate contract/compatibility qualification',
                winner=None,production_authorized=False,
                policy=dict(correction='restrict',restore_chronology='graph_after_relational_validation',
                            json_identity='typed_recursive_numeric_equality',snapshot_exactness='no_value_rewrite',
                            view_has_none='existing_key_presence_semantics',
                            equivalent_delivery='independent plain reports distinct from explicit redundant field corrections',
                            legacy='no blanket guarantee; preserve input, fail closed, explicit migration disposition'),
                unresolved=['exact redundant correction request identity granularity and persisted representation',
                            'real historical v1-v3 fixture support, save version and migration/rollback disposition',
                            'operational workload and acceptable performance/memory budgets',
                            'C# numeric range/precision and raw JSON parsing contract',
                            'repair implementation, release regression and independent follow-up'],
                prior_evidence_sha256=digest(Path(PREVIOUS).read_bytes()),
                source_metrics=metrics[CANDIDATE],counts=counts,residual=residual,
                release_save_rejections=[r for r in rows if r['family']=='release_save' and r['candidate_restore']['status']!='accepted'],
                released_semantic_violation=bad_save,raw_sha256=digest(raw.read_bytes()))
    output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print('CONTRACT_COUNTS='+canonical(counts))
    print('SELECTED_RESEARCH_TARGET=restrict_graph FUTURE_ALIGN=PRESERVED')
    print('RESIDUAL_WITNESS='+canonical(residual['witness_by_record']))
    print('RELEASE_SAVE_REJECTIONS='+canonical([r['scenario'] for r in result['release_save_rejections']]))
    print('RELEASED_TYPED_VIOLATION=REPRODUCED COMPATIBILITY_DISPOSITION=PENDING')


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
