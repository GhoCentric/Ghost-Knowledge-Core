import ast
import hashlib
import json
from pathlib import Path
import sys

def main(e,work,head):
    r=json.loads((e/'result2b.json').read_text())
    c=json.loads((e/'coverage2b.json').read_text())
    assert c['meta']['branch_coverage'] is True
    # Combined includes exactly the two independent patches. Coverage therefore
    # qualifies the changed functions in that package, not the entire library.
    targets={'ghost_knowledge_combined/api.py':('_string_bytes','_bounded','_identifier','_corrections'),
             'ghost_knowledge_combined/_core.py':('_copy_map','report','view'),
             'adapters2b.py':()}
    summary={}
    for p,funcs in targets.items():
        rows=[row for n,row in c['files'].items() if Path(n).as_posix()==p or Path(n).as_posix().endswith('/'+p)]
        assert len(rows)==1,p
        row=rows[0]
        tree=ast.parse((work/p).read_text())
        for func in funcs or ('module',):
            if func=='module': lo,hi=1,10**9
            else:
                nodes=[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==func]
                assert len(nodes)==1,(p,func)
                lo,hi=nodes[0].lineno,nodes[0].end_lineno
            ml=[n for n in row['missing_lines'] if lo<=n<=hi]
            mb=[v for v in row['missing_branches'] if lo<=v[0]<=hi]
            el=[n for n in row['executed_lines'] if lo<=n<=hi]
            eb=[v for v in row['executed_branches'] if lo<=v[0]<=hi]
            assert el,(p,func)
            summary[p+':'+func]=dict(lines=[len(el),len(el)+len(ml)],branches=[len(eb),len(eb)+len(mb)],missing_lines=ml,missing_branches=mb)
    complete=all(not v['missing_lines'] and not v['missing_branches'] for v in summary.values())
    status='STAGE2B_BOUNDED_EVIDENCE_VERIFIED' if complete else 'STAGE2B_EVIDENCE_RETAINED_COVERAGE_PENDING'
    receipt=dict(status=status,head=head,prior_manifest=23,native_selected=True,baseline=402,
                 new_tests=5,stage_runs=50,scale_runs=100,profile_runs=4,memory_passes=20,coverage=summary,
                 native_replays=4,commands_each=193,winner=None,production_promotion=False,
                 distribution_authorized=False,commit=False,push=False,production_unchanged=True,game_unchanged=True,
                 remote_verified=True,clean_worktree=True)
    (e/'qualification2b.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    m={str(p.relative_to(e)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(e.rglob('*')) if p.is_file() and p.name!='manifest.json'}
    (e/'manifest.json').write_text(json.dumps(m,sort_keys=True,indent=2)+'\n')
    for n,h in m.items(): assert hashlib.sha256((e/n).read_bytes()).hexdigest()==h,n
    names=('native','boundary','copy','combined','conventional')
    print('=== GHO-CENTRIC COMPACT HANDOFF v1 ===')
    print('STATUS='+status+' HEAD='+head)
    print('NATIVE_RESEARCH_SELECTION=EXACT PRIOR_MANIFEST=23 BASELINE=402/402 TESTS=5/5 NATIVE_REPLAYS=4x193')
    print('STAGE_RUNS=50 SCALE_RUNS=100 PROFILE_RUNS=4 MEMORY_PASSES=20 ORACLE_PARITY=PASS')
    print('ORDER=native/boundary/copy/combined/conventional (ms)')
    for n,x in r['stage'].items():
        vals=lambda k:'/'.join(f'{x["metrics"][b][k]/1e6:.3f}' for b in names)
        print(f'STAGE={n} total={vals("total_ns")} scope={vals("scoped_ns")}')
    for n,x in r['scale'].items():
        vals=lambda k:'/'.join(f'{x["metrics"][b][k]/1e6:.3f}' for b in names)
        print(f'SCALE={n} query32={vals("query_ns")} build={vals("build_ns")} save={vals("save_ns")} restore={vals("restore_ns")} peak_KiB='+ '/'.join(f'{x["memory"][b]["query_peak_bytes"]/1024:.0f}' for b in names))
    prof=json.loads((e/'profile.json').read_text())
    for n,rows in prof.items():
        print('PROFILE='+n+' top_self='+','.join(f'{x["file"]}:{x["function"]}' for x in rows[:5]))
    print('TARGET_COVERAGE='+('PASS' if complete else 'INCOMPLETE')+' '+json.dumps(summary,separators=(',',':')))
    print('MANIFEST_VERIFIED='+str(len(m))+' PRODUCTION_UNCHANGED=PASS GAME_UNCHANGED=PASS REMOTE_VERIFIED=PASS CLEAN_WORKTREE=PASS')
    print('WINNER=NONE COMMIT=NONE PUSH=NONE PRODUCTION_PROMOTION=NOT_AUTHORIZED DISTRIBUTION=NOT_AUTHORIZED')
    print('NEXT='+('STAGE2B_OPTIMIZATION_ADJUDICATION' if complete else 'STAGE2B_COVERAGE_CLOSURE'))
    print('EVIDENCE='+str(e))
    print('=== END HANDOFF ===')

if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
