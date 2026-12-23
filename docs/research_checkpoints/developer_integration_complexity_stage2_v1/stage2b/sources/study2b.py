"""Exact native candidate versus narrow independent optimizations and conventional."""
import cProfile
import json
from pathlib import Path
import pstats
import statistics
import sys
import study2a as a
import run_study as s1
from native_adapter import Native
from conventional_stage2 import Conventional
from adapters2b import Boundary, Copy, Combined

CLASSES={'native':Native,'boundary':Boundary,'copy':Copy,'combined':Combined,'conventional':Conventional}
NAMES=tuple(CLASSES)
REPEATS=5
ROOT=Path(__file__).resolve().parent
# Use the exact previously checked scale and scenario runner, changing only the
# research registry; conventional never changes.
a.CLASSES=CLASSES
a.NAMES=NAMES

def regress():
    saved=s1.CLASSES[1]; err=s1.KnowledgeError
    try:
        for n in s1.CASES:
            base=s1.run(n,'ghost')
            if s1.CASES[n][0]==0: continue
            for cls in (Boundary,Copy,Combined):
                s1.CLASSES[1]={'ghost':cls,'conventional':Conventional}
                s1.KnowledgeError=cls.error
                got=s1.run(n,'ghost')
                assert all(base[k]==got[k] for k in ('trace','counts','final_records')),n
                s1.CLASSES[1]=saved
                s1.KnowledgeError=err
    finally:
        s1.CLASSES[1]=saved
        s1.KnowledgeError=err

def profiling(out):
    data={}
    for n,call in [('stage_dynamic',lambda:a.stage('dynamic_fact_isolation','native')),
                   ('stage_faction',lambda:a.stage('faction_rule_change','native')),
                   ('distributed_512',lambda:a.scale('distributed_512','native')),
                   ('hub_512',lambda:a.scale('hub_512','native'))]:
        pr=cProfile.Profile();pr.runcall(call)
        pr.dump_stats(str(out/(n+'.prof')))
        st=pstats.Stats(pr)
        rows=sorted(st.stats.items(),key=lambda kv:kv[1][2],reverse=True)
        data[n]=[dict(file=Path(k[0]).name,line=k[1],function=k[2],calls=v[1],self_seconds=v[2],cumulative_seconds=v[3]) for k,v in rows[:30]]
    (out/'profile.json').write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')

def med(x): return statistics.median(x)
def main(out,prior):
    reference=json.loads((prior/'result2a.json').read_text())
    regress()
    profiling(out)
    report=dict(stage={},scale={},winner=None,repeats=REPEATS,limits=[
        'Exact Stage2A inspection queries and scale fixture. Conventional unchanged.',
        'Candidate boundary paths use exact compact JSON byte accounting only for flat plain string maps; full fallback retained.',
        'Copy paths only optimize plain strings and flat maps of strings, nested and other JSON copying retained.',
        'Full save/restore validation retained, no schema changes. Profile runs instrumented and separate from matched timing.',
        'Python wall time (not FPS); scale build includes fixture bookkeeping, memory includes fixture, not RSS.',
        'No assertion of universal superiority; speed rankings are telemetry not correctness gates.'])
    for n in a.s2.CASES:
        raw={b:[] for b in NAMES}
        expected=a.signature(reference['stage'][n]['raw']['native'][0])
        for i in range(REPEATS):
            for b in NAMES[i:]+NAMES[:i]:
                r=a.stage(n,b); assert a.signature(r)==expected,(n,b); raw[b].append(r)
        report['stage'][n]=dict(metrics=a.summarize_stage(raw),raw=raw)
        print('MATCHED_STAGE2B_STAGE',n,flush=True)
    for n in a.PROFILES:
        raw={b:[] for b in NAMES}
        expected=reference['scale'][n]['raw']['native'][0]['digest']
        for i in range(REPEATS):
            for b in NAMES[i:]+NAMES[:i]:
                r=a.scale(n,b);assert r['digest']==expected,(n,b);raw[b].append(r)
        metrics={b:{k:med([r[k] for r in runs]) for k in ('build_ns','query_ns','save_ns','restore_ns','save_bytes')} for b,runs in raw.items()}
        report['scale'][n]=dict(metrics=metrics,raw=raw,memory={b:a.memory(n,b) for b in NAMES})
        print('MATCHED_STAGE2B_SCALE',n,flush=True)
    report['sources']={}
    for b in ('native','boundary','copy','combined'):
        report['sources'][b]={n:s1.source_stats(ROOT/('ghost_knowledge_'+b)/n) for n in ('api.py','_core.py')}
    (out/'result2b.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('STAGE2B_ORACLE_PARITY=PASS')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
