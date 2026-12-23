"""Matched inspection workloads: original, public sidecar, native filter, comparator."""
import collections
import json
from pathlib import Path
import statistics
import sys
import time
import tracemalloc
import stage2_run as s2
import run_study as s1
from ghost_stage2 import Ghost
from conventional_stage2 import Conventional
from indexed import Indexed
from native_adapter import Native

CLASSES={'snapshot':Ghost,'indexed':Indexed,'native':Native,'conventional':Conventional}
NAMES=tuple(CLASSES)
PROFILES={'distributed_8':(8,4,False),'distributed_128':(128,16,False),
          'distributed_512':(512,16,False),'hub_512':(512,16,True)}
STAGE_REPEATS=8
SCALE_REPEATS=4
clock=time.perf_counter_ns

def stage(name,backend):
    saved=s2.CLASSES
    s2.CLASSES=CLASSES
    try:
        return s2.run(name,backend)
    finally:
        s2.CLASSES=saved

def signature(r):
    return {k:r[k] for k in ('trace','counts','records')}

def regression():
    base=s1.CLASSES[1]
    err=s1.KnowledgeError
    try:
        for name in s1.CASES:
            expected=s1.run(name,'ghost')
            if s1.CASES[name][0]==0:
                continue  # frozen class is deliberately unchanged
            for cls in (Indexed,Native):
                s1.CLASSES[1]={'ghost':cls,'conventional':Conventional}
                s1.KnowledgeError=cls.error
                got=s1.run(name,'ghost')
                assert all(got[k]==expected[k] for k in ('trace','counts','final_records')),name
                s1.CLASSES[1]=base
                s1.KnowledgeError=err
    finally:
        s1.CLASSES[1]=base
        s1.KnowledgeError=err

def build(profile,backend):
    n,nf,hub=PROFILES[profile]
    facts={f'f{i}':('subject','state','truth') for i in range(nf)}
    cls=CLASSES[backend]
    obj=cls(facts)
    labels={}; expected=collections.defaultdict(list)
    for i in range(n):
        a=f'a{i}'; fact=f'f{i%nf}'; listener='hub' if hub else f'a{(i+1)%n}'
        r=obj.observe(a,{'direction':'west','coat':'blue'},fact=fact)
        labels[r]=f'o{i}'
        expected[(a,fact)].append((f'o{i}',{'coat':'blue'},None,None))
        t=obj.observe(a,{'direction':'east'},fact=fact,fields={r:['direction']})
        labels[t]=f'c{i}'
        expected[(a,fact)].append((f'c{i}',{'direction':'east'},None,None))
        d=obj.report(a,listener,r,{'coat':'blue'})
        labels[d]=f'r{i}'
        expected[(listener,fact)].append((f'r{i}',{'coat':'blue'},a,f'o{i}'))
    return obj,labels,expected,facts

def queries(profile):
    n,nf,hub=PROFILES[profile]
    actors=['hub' if hub else 'a0',f'a{n//2}',f'a{n-1}','uninformed']
    # Exactly 32 calls: active and empty, include unknown fact and actors.
    return [(actors[i%4],f'f{(i//4)%nf}' if i<28 else 'unknown') for i in range(32)]

def normalize(rows,labels):
    # Conventional current view omits provenance; comparison is bounded to
    # exact record identities and current payloads on scale. Stage traces
    # compare full history/provenance independently.
    return [(labels[r['id']],r['details']) for r in rows]

def wanted(expected,key):
    return [(r,d) for r,d,_,_ in expected.get(key,[])]

def scale(profile,backend):
    start=clock(); obj,labels,expected,facts=build(profile,backend); build_ns=clock()-start
    start=clock(); raw=obj.dump(); save_ns=clock()-start
    fresh=CLASSES[backend](facts)
    start=clock(); fresh.restore(raw); restore_ns=clock()-start
    assert fresh.dump()==raw
    qs=queries(profile)
    signature_rows=[]; ns=[]
    for a,f in qs:
        start=clock(); rows=fresh.scoped_view(a,f); ns.append(clock()-start)
        normal=normalize(rows,labels)
        assert normal==wanted(expected,(a,f)),(profile,backend,a,f)
        signature_rows.append(normal)
    return dict(build_ns=build_ns,save_ns=save_ns,restore_ns=restore_ns,query_ns=sum(ns),
                query_samples_ns=ns,save_bytes=len(raw),digest=s1.digest(signature_rows),records=len(labels),calls=len(qs))

def attribution(profile):
    obj,labels,expected,_=build(profile,'snapshot')
    totals=collections.Counter()
    for a,f in queries(profile):
        t=clock(); rec=obj.world.snapshot()['records']; totals['snapshot_ns']+=clock()-t
        t=clock(); view=obj.view(a); totals['view_ns']+=clock()-t
        t=clock(); out=[r for r in view if rec[r['id']]['fact_ref']==f]; totals['filter_ns']+=clock()-t
        assert normalize(out,labels)==wanted(expected,(a,f))
    return dict(totals)

def memory(profile,backend):
    # One separate tracing pass: full build plus query peak; not RSS.
    tracemalloc.start()
    try:
        obj,labels,expected,_=build(profile,backend)
        retained,build_peak=tracemalloc.get_traced_memory()
        tracemalloc.reset_peak()
        for a,f in queries(profile):
            rows=obj.scoped_view(a,f)
            assert normalize(rows,labels)==wanted(expected,(a,f))
        _,query_peak=tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    # Retained includes oracle labels/expected fixture, not isolated backend.
    return dict(retained_bytes=retained,build_peak_bytes=build_peak,query_peak_bytes=query_peak,
                sidecar_shallow_bytes=sys.getsizeof(obj._record_facts) if backend=='indexed' else 0)

def med(xs):
    return statistics.median(xs)

def summarize_stage(raw):
    return {b:dict(total_ns=med([sum(sum(v) for v in r['timings_ns'].values()) for r in runs]),
                   scoped_ns=med([sum(r['timings_ns']['scoped_view']) for r in runs]),
                   operations_ns={k:med([sum(r['timings_ns'][k]) for r in runs]) for k in runs[0]['timings_ns']},
                   operation_calls={k:len(v) for k,v in runs[0]['timings_ns'].items()}) for b,runs in raw.items()}

def main(out,prior):
    reference=json.loads((prior/'stage2_result.json').read_text())
    report={'stage':{},'scale':{},'winner':None,'stage_repeats':STAGE_REPEATS,'scale_repeats':SCALE_REPEATS,
            'limits':['Bounded same-owner adapters; all writes through adapter; no out-of-band sidecar mutation allowed.',
                      'Native filter is a research-only optional actor view argument; no new persistent index or schema.',
                      'Stage timings are per-call inspection sums; scaling queries are fixed 32 calls, not FPS.',
                      'Scale fixture compares current IDs/payload; Stage 2 checks full history and provenance.',
                      'Memory traced Python allocations include fixture bookkeeping; not RSS.',
                      'Source metrics include sidecar code and native changes, not human authoring time.']}
    regression()
    for name in s2.CASES:
        raw={b:[] for b in NAMES}
        expected=reference['cases'][name]['semantic']
        for i in range(STAGE_REPEATS):
            for b in NAMES[i%4:]+NAMES[:i%4]:
                r=stage(name,b); assert signature(r)==expected,(name,b); raw[b].append(r)
        report['stage'][name]=dict(metrics=summarize_stage(raw),raw=raw)
        print('MATCHED_STAGE2',name,flush=True)
    for profile in PROFILES:
        raw={b:[] for b in NAMES}; sig=None
        for i in range(SCALE_REPEATS):
            for b in NAMES[i:]+NAMES[:i]:
                r=scale(profile,b)
                if sig is None: sig=r['digest']
                assert r['digest']==sig,(profile,b)
                raw[b].append(r)
        m={b:{k:med([r[k] for r in runs]) for k in ('build_ns','query_ns','save_ns','restore_ns','save_bytes')} for b,runs in raw.items()}
        attr=[attribution(profile) for _ in range(SCALE_REPEATS)]
        report['scale'][profile]=dict(metrics=m,raw=raw,attribution_raw=attr,
            attribution_ns={k:med([r[k] for r in attr]) for k in attr[0]},
            memory={b:memory(profile,b) for b in NAMES})
        print('MATCHED_SCALE',profile,flush=True)
    root=Path(__file__).resolve().parent
    report['sources']={n:s1.source_stats(root/n) for n in ('ghost_extended.py','ghost_stage2.py','conventional_extended.py','conventional_stage2.py','indexed.py','native_adapter.py','ghost_knowledge_preview/api.py','ghost_knowledge_preview/_core.py','ghost_knowledge_native/api.py','ghost_knowledge_native/_core.py')}
    (out/'result2a.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print('STAGE2A_ORACLE_PARITY=PASS')

if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
