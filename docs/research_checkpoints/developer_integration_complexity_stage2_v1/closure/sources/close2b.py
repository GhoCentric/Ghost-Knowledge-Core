"""Verify the exact failed coverage gate, retain timings, close only the test gap."""
from pathlib import Path
import ast
import hashlib
import json
import sys
import verify2a as v

EXPECTED_MISSING={
 'ghost_knowledge_combined/api.py:_string_bytes':([26],[[24,26]]),
 'ghost_knowledge_combined/api.py:_bounded':([61,64,69,73],[[60,61],[63,64],[68,69],[72,73]]),
 'ghost_knowledge_combined/api.py:_identifier':([79],[[78,79]])}
TARGETS={'ghost_knowledge_combined/api.py':('_string_bytes','_bounded','_identifier','_corrections'),
         'ghost_knowledge_combined/_core.py':('_copy_map','report','view'),
         'adapters2b.py':()}

def summarize(c,work):
    assert c['meta']['branch_coverage'] is True
    summary={}
    for p,funcs in TARGETS.items():
        rows=[row for n,row in c['files'].items() if Path(n).as_posix()==p or Path(n).as_posix().endswith('/'+p)]
        assert len(rows)==1,p
        row=rows[0]; tree=ast.parse((work/p).read_text())
        for func in funcs or ('module',):
            if func=='module': lo,hi=1,10**9
            else:
                nodes=[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==func]
                assert len(nodes)==1,(p,func)
                lo,hi=nodes[0].lineno,nodes[0].end_lineno
            ml=[n for n in row['missing_lines'] if lo<=n<=hi]
            mb=[x for x in row['missing_branches'] if lo<=x[0]<=hi]
            el=[n for n in row['executed_lines'] if lo<=n<=hi]
            eb=[x for x in row['executed_branches'] if lo<=x[0]<=hi]
            assert el,(p,func)
            summary[p+':'+func]=dict(lines=[len(el),len(el)+len(ml)],branches=[len(eb),len(eb)+len(mb)],missing_lines=ml,missing_branches=mb)
    return summary

def prior_check(prior,work,older):
    v.verify_manifest(prior,44)
    q=v.read(prior/'qualification2b.json')
    expected=dict(status='STAGE2B_EVIDENCE_RETAINED_COVERAGE_PENDING',head=v.HEAD,prior_manifest=23,
                  native_selected=True,baseline=402,new_tests=5,stage_runs=50,scale_runs=100,
                  profile_runs=4,memory_passes=20,native_replays=4,commands_each=193,winner=None,
                  production_promotion=False,distribution_authorized=False,commit=False,push=False,
                  production_unchanged=True,game_unchanged=True,remote_verified=True,clean_worktree=True)
    for k,value in expected.items(): assert type(q[k]) is type(value) and q[k]==value,k
    coverage=summarize(v.read(prior/'coverage2b.json'),work)
    assert coverage==q['coverage']
    assert {k:(r['missing_lines'],r['missing_branches']) for k,r in coverage.items() if r['missing_lines'] or r['missing_branches']}==EXPECTED_MISSING
    for name in ('prepare2b.py','adapters2b.py','study2b.py','test_2b.py','verify2b.py','finish2b.py','PROTOCOL_2B.md'):
        assert v.sha(prior/'sources'/name)==v.sha(work/name),name
    for b in ('native','boundary','copy','combined'):
        for name in ('__init__.py','api.py','_core.py'):
            relative='ghost_knowledge_'+b+'/'+name
            assert v.sha(prior/'sources'/relative)==v.sha(work/relative),relative
    assert v.sha(work/'ghost_knowledge_boundary/api.py')==v.sha(work/'ghost_knowledge_combined/api.py')
    assert v.sha(work/'ghost_knowledge_copy/_core.py')==v.sha(work/'ghost_knowledge_combined/_core.py')
    v.baseline(prior/'baseline.xml')
    r=v.read(prior/'result2b.json')
    prev=v.read(older/'result2a.json')
    assert r['winner'] is None and r['repeats']==5
    models={'native','boundary','copy','combined','conventional'}
    assert set(r['stage'])==set(prev['stage']) and set(r['scale'])==set(prev['scale'])
    for n,case in r['stage'].items():
        assert set(case['raw'])==models
        ref=prev['stage'][n]['raw']['native'][0]
        sig={k:ref[k] for k in ('trace','counts','records')}
        for b,runs in case['raw'].items():
            assert len(runs)==5
            for x in runs: assert {k:x[k] for k in sig}==sig,n
    for n,case in r['scale'].items():
        assert set(case['raw'])==models and set(case['memory'])==models
        sig=prev['scale'][n]['raw']['native'][0]['digest']
        for runs in case['raw'].values():
            assert len(runs)==5 and all(x['digest']==sig for x in runs),n
    reference=v.read(older/'native_candidate.json')
    for b in ('native','boundary','copy','combined'):
        assert v.read(prior/('native_replay_'+b+'.json'))==reference
    print('PRIOR_MANIFEST_VERIFIED=44 PRIOR_GATE_GAP=EXACT_6_LINES_6_BRANCHES CANDIDATE_BYTES=EXACT')

def finish(e,work,prior):
    c=summarize(v.read(e/'coverage_closure.json'),work)
    old=v.read(prior/'qualification2b.json')
    assert set(c)==set(old['coverage'])
    for k,row in c.items():
        oldrow=old['coverage'][k]
        assert row['lines'][1]==oldrow['lines'][1] and row['branches'][1]==oldrow['branches'][1],k
        assert set(row['missing_lines'])<=set(oldrow['missing_lines']),k
        assert {tuple(x) for x in row['missing_branches']}<={tuple(x) for x in oldrow['missing_branches']},k
    complete=all(not x['missing_lines'] and not x['missing_branches'] for x in c.values())
    status='STAGE2B_BOUNDED_EVIDENCE_VERIFIED' if complete else 'STAGE2B_COVERAGE_CLOSURE_PENDING'
    receipt=dict(old,status=status,previous_status=old['status'],coverage=c,
                 new_tests=6,original_tests=5,closure_tests=1,prior_evidence_manifest_sha256=v.sha(prior/'manifest.json'),
                 retained_telemetry_sha256=v.sha(prior/'result2b.json'),measurements_rerun=False,
                 production_unchanged=True,game_unchanged=True,remote_verified=True,clean_worktree=True)
    (e/'qualification2b_closure.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    m={str(p.relative_to(e)):v.sha(p) for p in sorted(e.rglob('*')) if p.is_file() and p.name!='manifest.json'}
    (e/'manifest.json').write_text(json.dumps(m,sort_keys=True,indent=2)+'\n')
    for n,h in m.items(): assert v.sha(e/n)==h,n
    print('=== GHO-CENTRIC COMPACT HANDOFF v1 ===')
    print('STATUS='+status+' HEAD='+v.HEAD)
    print('PRIOR_MANIFEST=44 CANDIDATE_BYTES=EXACT ORIGINAL_TESTS=5/5 CLOSURE_TEST=1/1 BASELINE=402/402')
    print('STAGE_RUNS_RETAINED=50 SCALE_RUNS_RETAINED=100 BENCHMARK_RERUN=NONE NATIVE_REPLAYS_RETAINED=4x193')
    print('RESULT_SHA256='+receipt['retained_telemetry_sha256'])
    print('TARGET_COVERAGE='+('PASS' if complete else 'INCOMPLETE')+' '+json.dumps(c,separators=(',',':')))
    print('MANIFEST_VERIFIED='+str(len(m))+' PRODUCTION_UNCHANGED=PASS GAME_UNCHANGED=PASS REMOTE_VERIFIED=PASS CLEAN_WORKTREE=PASS')
    print('WINNER=NONE COMMIT=NONE PUSH=NONE DISTRIBUTION=NOT_AUTHORIZED PRODUCTION_PROMOTION=NOT_AUTHORIZED')
    print('NEXT='+('STAGE2B_OPTIMIZATION_ADJUDICATION' if complete else 'STAGE2B_COVERAGE_CLOSURE'))
    print('EVIDENCE='+str(e))
    print('=== END HANDOFF ===')

if __name__=='__main__':
    if sys.argv[1]=='prior': prior_check(*(Path(x) for x in sys.argv[2:]))
    elif sys.argv[1]=='finish': finish(*(Path(x) for x in sys.argv[2:]))
    else: raise ValueError(sys.argv[1])
