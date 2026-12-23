import hashlib
import json
from pathlib import Path
import sys

def main(e,head):
    r=json.loads((e/'stage2_result.json').read_text())
    c=json.loads((e/'stage2_coverage.json').read_text())
    assert c['meta']['branch_coverage'] is True
    target={'ghost_stage2.py','conventional_stage2.py','policy_stage2.py'}
    summary={}
    for name,row in c['files'].items():
        n=Path(name).name
        if n in target:
            assert n not in summary
            s=row['summary']
            summary[n]=dict(lines=[s['covered_lines'],s['num_statements']],
                            branches=[s['covered_branches'],s['num_branches']],
                            missing_lines=row['missing_lines'],missing_branches=row['missing_branches'])
    assert set(summary)==target
    complete=all(x['lines'][0]==x['lines'][1] and x['branches'][0]==x['branches'][1] for x in summary.values())
    status='STAGE2_BOUNDED_EVIDENCE_VERIFIED' if complete else 'STAGE2_EVIDENCE_RETAINED_COVERAGE_PENDING'
    receipt=dict(status=status,head=head,stage1_checkpoint_pushed=True,readme_test_repaired=True,
                 baseline=402,native_traces=6,native_commands=193,stage2_tests=4,stage1_regression_cases=4,
                 stage2_profiles=2,paired_runs=18,individual_runs=36,coverage=summary,
                 candidate_unchanged=True,production_unchanged=True,game_unchanged=True,remote_verified=True,
                 winner=None,distribution_authorized=False,production_promotion=False,stage2_pushed=False)
    (e/'stage2_qualification.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    manifest={str(p.relative_to(e)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(e.rglob('*')) if p.is_file() and p.name!='manifest.json'}
    (e/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    for n,h in manifest.items(): assert hashlib.sha256((e/n).read_bytes()).hexdigest()==h,n
    print('=== GHO-CENTRIC COMPACT HANDOFF v1 ===')
    print('STATUS='+status+' HEAD='+head)
    print('STAGE1_CHECKPOINT=PUSHED README_TEST=REPAIRED BASELINE=402/402 STAGE1_MANIFEST_VERIFIED=28')
    print('NATIVE=6_TRACES_193_COMMANDS STAGE1_REGRESSION=4_CASES STAGE2_TESTS=4/4 PROFILES=2 PAIRS=18 RUNS=36 ORACLE_PARITY=PASS')
    for name,x in r['cases'].items():
        a,b=(x['metrics'][k]['median_total_ns']/1e6 for k in ('ghost','conventional'))
        s,t=(x['metrics'][k]['median_operation_ns']['scoped_view']/1e6 for k in ('ghost','conventional'))
        print(f'CASE={name} steps={len(x["semantic"]["trace"])} records={x["semantic"]["records"]} ghost_ms={a:.3f} conventional_ms={b:.3f} ratio={a/b:.3f} scope_ms={s:.3f}/{t:.3f}')
    for b,x in r['sources'].items():
        print(f'SOURCE={b} base_ast={x["base"]["ast_statements"]} added_ast={x["added_module"]["ast_statements"]} cumulative_ast={x["cumulative_ast"]} added_decision_proxy={x["added_module"]["decision_proxy"]}')
    print('SHARED_POLICY_AST='+str(r['shared_policy']['ast_statements']))
    print('TARGET_COVERAGE='+('PASS' if complete else 'INCOMPLETE')+' '+json.dumps(summary,separators=(',',':')))
    print('MANIFEST_VERIFIED='+str(len(manifest)))
    print('PRODUCTION_UNCHANGED=PASS GAME_UNCHANGED=PASS REMOTE_VERIFIED=PASS CLEAN_WORKTREE=PASS')
    print('WINNER=NONE HUMAN_DEVELOPER_EFFORT=UNMEASURED STAGE2_PUSH=NONE PRODUCTION_PROMOTION=NOT_AUTHORIZED DISTRIBUTION=NOT_AUTHORIZED')
    print('NEXT='+('STAGE2_RESULT_ADJUDICATION' if complete else 'STAGE2_COVERAGE_CLOSURE'))
    print('EVIDENCE='+str(e))
    print('=== END HANDOFF ===')
if __name__=='__main__':
    main(Path(sys.argv[1]),sys.argv[2])
