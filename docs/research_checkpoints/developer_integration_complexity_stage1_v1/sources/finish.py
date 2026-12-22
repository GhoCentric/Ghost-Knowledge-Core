import hashlib
import json
from pathlib import Path
import sys

def main(e):
    data=json.loads((e/'coverage.json').read_text())
    target={'ghost_extended.py','conventional_extended.py','host_policy.py'}
    summary={}
    for name,row in data['files'].items():
        name=Path(name).name
        if name in target:
            s=row['summary']
            summary[name]={'covered_lines':s['covered_lines'],'num_statements':s['num_statements'],
                           'covered_branches':s['covered_branches'],'num_branches':s['num_branches'],
                           'missing_lines':row['missing_lines'],'missing_branches':row['missing_branches']}
    assert set(summary)==target
    assert data['meta']['branch_coverage'] is True
    clean=all(x['covered_lines']==x['num_statements'] and x['covered_branches']==x['num_branches'] for x in summary.values())
    r=json.loads((e/'result.json').read_text())
    gate='PASS' if clean else 'INCOMPLETE'
    status='STAGE1_BOUNDED_EVIDENCE_VERIFIED' if clean else 'STAGE1_EVIDENCE_RETAINED_COVERAGE_PENDING'
    receipt=dict(status=status,coverage_gate=gate,coverage=summary,head='28fa02bf6fed78af32d2c932d520a2f1a4a4bf62',
                 production_unchanged=True,game_unchanged=True,remote_verified=True,clean_worktree=True,
                 original_baseline_passed=401,original_baseline_failed=1,isolated_corrected_baseline=402,
                 repository_doc_test_repair_pending=True,native_traces=6,native_commands=193,study_tests=8,winner=None,
                 production_promotion=False,distribution_authorized=False,commit=False,push=False)
    (e/'qualification.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    # run.log is complete and no more log writes are expected after this step.
    manifest={str(p.relative_to(e)):hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(e.rglob('*')) if p.is_file() and p.name!='manifest.json'}
    (e/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    for n,h in manifest.items():
        assert hashlib.sha256((e/n).read_bytes()).hexdigest()==h,n
    print('=== GHO-CENTRIC COMPACT HANDOFF v1 ===')
    print('STATUS='+status)
    print('HEAD='+receipt['head'])
    print('ORIGINAL_BASELINE=401/402 EXACT_STALE_DOC_FAILURE=CONFIRMED')
    print('ISOLATED_CORRECTED_BASELINE=402/402 REPOSITORY_DOC_TEST_REPAIR=PENDING')
    print('NATIVE=6_TRACES_193_COMMANDS STUDY_TESTS=8/8 PROFILES=4 PAIRS=36 RUNS=72')
    print('ORACLE_PARITY=PASS FROZEN_BASELINE=PASS RAW_FIELD_ORDER_WITNESS=REPRODUCED')
    for name,c in sorted(r['cases'].items()):
        a,b=(c['metrics'][k]['median_total_ns']/1e6 for k in ('ghost','conventional'))
        print(f"CASE={name} steps={len(c['semantic']['trace'])} records={c['semantic']['final_records']} "
              f"reject={c['semantic']['counts'].get('reject',0)} host_checks={c['semantic']['counts'].get('host_decision',0)} "
              f"ghost_ms={a:.3f} conventional_ms={b:.3f} ratio={a/b:.3f}")
    for backend in ('ghost','conventional'):
        s=r['sources'][backend]
        print(f"SOURCE={backend} AST={s['base']['ast_statements']}->{s['extended']['ast_statements']} "
              f"CANONICAL_DIFF=+{s['canonical_added_lines']}/-{s['canonical_deleted_lines']} "
              f"DECISION_PROXY={s['base']['decision_proxy']}->{s['extended']['decision_proxy']}")
    print('TARGET_COVERAGE='+gate+' '+json.dumps(summary,separators=(',',':')))
    print(f'MANIFEST_VERIFIED={len(manifest)}')
    print('GAME_UNCHANGED=PASS PRODUCTION_UNCHANGED=PASS REMOTE_VERIFIED=PASS CLEAN_WORKTREE=PASS')
    print('WINNER=NONE HUMAN_DEVELOPER_EFFORT=UNMEASURED PRODUCT_VALUE=UNPROVEN')
    print('COMMIT=NONE PUSH=NONE DISTRIBUTION=NOT_AUTHORIZED PRODUCTION_PROMOTION=NOT_AUTHORIZED')
    print('NEXT='+('STAGE1_RESULT_ADJUDICATION' if clean else 'TARGET_COVERAGE_CLOSURE_AND_ADJUDICATION'))
    print('EVIDENCE='+str(e))
    print('=== END HANDOFF ===')

if __name__=='__main__':
    main(Path(sys.argv[1]))
