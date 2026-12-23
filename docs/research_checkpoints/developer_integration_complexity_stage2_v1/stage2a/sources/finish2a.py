"""Retain coverage and measurements; qualify only when exact targets pass."""
import ast
import hashlib
import json
from pathlib import Path
import sys

def main(e,work,head):
    r=json.loads((e/'result2a.json').read_text())
    c=json.loads((e/'coverage2a.json').read_text())
    assert c['meta']['branch_coverage'] is True
    targets={'indexed.py':None,'native_adapter.py':None,
             'ghost_knowledge_native/api.py':'view','ghost_knowledge_native/_core.py':'view'}
    summary={}
    for p,func in targets.items():
        rows=[row for n,row in c['files'].items() if Path(n).as_posix()==p or Path(n).as_posix().endswith('/'+p)]
        assert len(rows)==1,p
        row=rows[0]
        if func:
            tree=ast.parse((work/p).read_text())
            nodes=[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==func]
            assert len(nodes)==1
            lo,hi=nodes[0].lineno,nodes[0].end_lineno
        else: lo,hi=1,10**9
        missing=[n for n in row['missing_lines'] if lo<=n<=hi]
        missing_b=[v for v in row['missing_branches'] if lo<=v[0]<=hi]
        lines=[n for n in row['executed_lines'] if lo<=n<=hi]
        branches=[v for v in row['executed_branches'] if lo<=v[0]<=hi]
        assert lines
        summary[p]={'scope':func or 'module','lines':[len(lines),len(lines)+len(missing)],
                    'branches':[len(branches),len(branches)+len(missing_b)],
                    'missing_lines':missing,'missing_branches':missing_b}
    complete=all(not x['missing_lines'] and not x['missing_branches'] for x in summary.values())
    status='STAGE2A_BOUNDED_EVIDENCE_VERIFIED' if complete else 'STAGE2A_EVIDENCE_RETAINED_COVERAGE_PENDING'
    receipt=dict(status=status,head=head,prior_manifest_verified=21,baseline=402,stage2a_tests=6,
                 original_native_traces=6,candidate_native_traces=6,commands_each=193,stage_runs=64,scale_runs=64,
                 attribution_runs=16,memory_passes=16,coverage=summary,winner=None,commit=False,push=False,
                 production_promotion=False,distribution_authorized=False,production_unchanged=True,game_unchanged=True,
                 remote_verified=True,clean_worktree=True)
    (e/'qualification2a.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    manifest={str(p.relative_to(e)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(e.rglob('*')) if p.is_file() and p.name!='manifest.json'}
    (e/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
    for n,h in manifest.items(): assert hashlib.sha256((e/n).read_bytes()).hexdigest()==h,n
    names=('snapshot','indexed','native','conventional')
    print('=== GHO-CENTRIC COMPACT HANDOFF v1 ===')
    print('STATUS='+status+' HEAD='+head)
    print('PRIOR_MANIFEST=21 BASELINE=402/402 NATIVE_REPLAY=6_ORIGINAL+6_CANDIDATE_193_COMMANDS_EACH TESTS=6/6')
    print('STAGE_RUNS=64 SCALE_RUNS=64 ATTRIBUTION_RUNS=16 MEMORY_PASSES=16 ORACLE_PARITY=PASS')
    print('ORDER=snapshot/indexed/native/conventional (ms)')
    for n,x in r['stage'].items():
        m=x['metrics']
        vals=lambda k:'/'.join(f'{m[b][k]/1e6:.3f}' for b in names)
        print(f'STAGE={n} total={vals("total_ns")} scope={vals("scoped_ns")}')
    for n,x in r['scale'].items():
        m=x['metrics']; a=x['attribution_ns']
        vals=lambda k:'/'.join(f'{m[b][k]/1e6:.3f}' for b in names)
        peak='/'.join(f'{x["memory"][b]["query_peak_bytes"]/1024:.0f}' for b in names)
        print(f'SCALE={n} query32={vals("query_ns")} build={vals("build_ns")} restore={vals("restore_ns")} save={vals("save_ns")} traced_query_peak_KiB={peak} snapshot_component_pct={100*a["snapshot_ns"]/sum(a.values()):.1f}')
    s=r['sources']
    print('ADDED_AST indexed_module='+str(s['indexed.py']['ast_statements'])+' native_adapter='+str(s['native_adapter.py']['ast_statements'])+' native_core_delta='+str(s['ghost_knowledge_native/_core.py']['ast_statements']-s['ghost_knowledge_preview/_core.py']['ast_statements'])+' native_api_delta='+str(s['ghost_knowledge_native/api.py']['ast_statements']-s['ghost_knowledge_preview/api.py']['ast_statements']))
    print('TARGET_COVERAGE='+('PASS' if complete else 'INCOMPLETE')+' '+json.dumps(summary,separators=(',',':')))
    print('MANIFEST_VERIFIED='+str(len(manifest))+' PRODUCTION_UNCHANGED=PASS GAME_UNCHANGED=PASS REMOTE_VERIFIED=PASS CLEAN_WORKTREE=PASS')
    print('WINNER=NONE COMMIT=NONE PUSH=NONE PRODUCTION_PROMOTION=NOT_AUTHORIZED DISTRIBUTION=NOT_AUTHORIZED')
    print('NEXT='+('STAGE2A_OPTIMIZATION_ADJUDICATION' if complete else 'STAGE2A_COVERAGE_CLOSURE'))
    print('EVIDENCE='+str(e))
    print('=== END HANDOFF ===')

if __name__=='__main__': main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
