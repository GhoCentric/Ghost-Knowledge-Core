"""Read-only bounded chronology and reachability probe. No production changes."""
import copy, hashlib, itertools, json, sys, time, types, tracemalloc
from pathlib import Path
from research.chronology_integrity_v2 import KINDS, edges, feasible, orders
from research.hardening_forensics import source_for, POLICIES

HASHES=('66b3587ed9f4b09ed10897ba66b95b662f84119286e1f6c2faefc34a044c11ae','383c3405d79de03b9fc8d2bff6fa1a90643c4d718470bc76e46d27ee6d502898','172d941a068a90b067d4112e1acb0d95e4374088cd13123ae318fb769be4751c','231ced739f166550da7cbd614262192dfd3e5a7621012af0d2ebff7c76d85e55','51f5c535cbcaf20a392100ff7bb498f7406bcbd8c99b2c9b7f414079e7274d6b','2810fe1d0163160b4ea6bc628a969e1d4e859643a55e47317ea4c4eace605c77')
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x): return hashlib.sha256(canonical(x).encode()).hexdigest()
def load():
    src=Path('ghost_knowledge/core.py').read_text(); out={}
    for p,h in zip(POLICIES,HASHES):
        s=source_for(src,p); assert hashlib.sha256(s.encode()).hexdigest()==h,p
        m=types.ModuleType('chrono_v2_'+p); sys.modules[m.__name__]=m; exec(compile(s,m.__name__,'exec'),m.__dict__); out[p]=m
    return out

def seed(m):
    w=m.KnowledgeWorld(); w.fact('f',subject='s',predicate='p',value='truth'); w.fact('g',subject='s',predicate='q',value='other')
    a=w.observe('a','f',details={'x':1,'y':2}); b=w.observe('b','f',details={'x':1,'y':2}); c=w.observe('b','g',details={'x':9}); d=w.report('a','b',a); e=w.report('a','b',a,details={'x':1},supersedes_fields={b:['x'],d:['x']}); return w.snapshot(),(a,b,c,d,e)

def cases(m):
    base,(a,b,c,d,e)=seed(m)
    # 24 actor permutations x 4 whole choices x 4 field choices x 3 equivalence choices x 2 sources.
    for order,whole,fields,eq,source in itertools.product(itertools.permutations([b,c,d,e]),((),(b,),(d,),(b,d)),({}, {b:['x']},{d:['x']},{b:['x'],d:['x']}),(None,b,d),(a,b)):
        s=copy.deepcopy(base); s['actor_records']['b']=list(order); r=s['records'][e]; r.update(supersedes=list(whole),supersedes_fields=fields,equivalent_to=eq,source_record=source,source_actor=s['records'][source]['actor']); yield s
    # Independent cross-actor chronology family: two reports, each from a different observation.
    w=m.KnowledgeWorld(); w.fact('f',subject='s',predicate='p',value='truth'); a=w.observe('a','f',details={'x':1}); b=w.observe('b','f',details={'x':1}); c=w.report('a','b',a); d=w.report('b','a',b)
    for ao,bo in itertools.product(itertools.permutations([a,d]),itertools.permutations([b,c])):
        s=w.snapshot(); s['actor_records']={'a':list(ao),'b':list(bo)}; yield s

    # Genuine equivalent delivery, then mutate listener order and equivalence target.
    w=m.KnowledgeWorld(); w.fact('f',subject='s',predicate='p',value='truth')
    a=w.observe('a','f',details={'x':2}); d=w.observe('d','f',details={'x':2})
    b=w.observe('b','f',details={'x':1}); r=w.report('a','b',a,supersedes_fields={b:['x']})
    q=w.report('d','b',d,supersedes_fields={b:['x']})
    base=w.snapshot(); assert base['records'][q]['equivalent_to']==r
    for order,eq in itertools.product(itertools.permutations([b,r,q]),(None,b,r,q)):
        s=copy.deepcopy(base); s['actor_records']['b']=list(order); s['records'][q]['equivalent_to']=eq; yield s

    # IR-007: independent equal-payload deliveries are not semantic corrections.
    w=m.KnowledgeWorld(); w.fact('f',subject='s',predicate='p',value='truth')
    a=w.observe('a','f',details={'x':1}); d=w.observe('d','f',details={'x':1})
    r=w.report('a','b',a); q=w.report('d','b',d); base=w.snapshot()
    for order,eq in itertools.product(itertools.permutations([r,q]),(None,r,q)):
        s=copy.deepcopy(base); s['actor_records']['b']=list(order); s['records'][q]['equivalent_to']=eq; yield s
    # F002: field correction and later whole correction, different record kinds.
    w=m.KnowledgeWorld(); w.fact('f',subject='s',predicate='p',value='truth')
    a=w.observe('a','f',details={'x':2,'y':3}); b=w.observe('b','f',details={'x':1,'y':3})
    r=w.report('a','b',a,details={'x':2},supersedes_fields={b:['x']})
    q=w.observe('b','f',details={'x':3,'y':4},supersedes=[b]); base=w.snapshot()
    for order in itertools.permutations([b,r,q]):
        s=copy.deepcopy(base); s['actor_records']['b']=list(order); yield s

def replay(m,s,seq,restart=False):
    w=m.KnowledgeWorld()
    for k,v in s['facts'].items(): w.fact(k,**v)
    for rid in seq:
        r=s['records'][rid]; kw=dict(details=r['details'],supersedes=r['supersedes'],supersedes_fields=r['supersedes_fields'])
        if r['equivalent_to'] is not None:
            # Enumerate nonempty subsets of existing replacement field requests in caller.
            target=s['records'][r['equivalent_to']]; pairs=[(t,f) for t,fs in target['supersedes_fields'].items() for f in fs]
            options=[]
            for n in range(1,len(pairs)+1):
                for sub in itertools.combinations(pairs,n):
                    fs={}
                    for t,f in sub: fs.setdefault(t,[]).append(f)
                    options.append(fs)
        else: options=[kw['supersedes_fields']]
        # All successful matching choices produce the same persisted prefix; choose first.
        found=None
        for fs in options:
            trial=copy.deepcopy(w); kw['supersedes_fields']=fs
            try:
                got=trial.observe(r['actor'],r['fact_ref'],**kw) if r['kind']=='observation' else trial.report(r['source_actor'],r['actor'],r['source_record'],**kw)
            except m.KnowledgeError: continue
            if got==rid and canonical(trial.snapshot()['records'].get(rid))==canonical(r): found=trial; break
        if found is None: return False
        w=found
        if restart:
            try: w=m.KnowledgeWorld.restore(w.snapshot())
            except m.KnowledgeError: return False
    return canonical(w.snapshot())==canonical(s)

def run(mods,out):
    raw=Path(out).with_suffix(".jsonl").open("w")
    rows={}; witnesses={}; full=set(KINDS)
    for p,m in mods.items():
        counts={k:0 for k in ('cases','restore_accept','restore_reject','unexpected_exception','graph_feasible','restore_and_feasible','reachable','reachable_restore_reject','feasible_accepted_unreachable','reachable_continuation_failure','reachable_graph_reject')}; ab={k:0 for k in KINDS}; masks={str(i):0 for i in range(32)}; wh={}
        for s in cases(mods['baseline']):
            counts['cases']+=1; es=edges(s); all_e=set().union(*es.values()); nodes=s['records']; seqs=list(orders(nodes,all_e)); f=feasible(nodes,all_e); assert f==bool(seqs)
            counts['graph_feasible']+=f
            try:
                restored=m.KnowledgeWorld.restore(copy.deepcopy(s)); assert canonical(restored.snapshot())==canonical(s); accepted=True
            except m.KnowledgeError: accepted=False
            except Exception as exc:
                accepted=False; counts['unexpected_exception']+=1; wh.setdefault('unexpected_exception',{'snapshot':s,'error':type(exc).__name__+': '+str(exc)})
            counts['restore_accept' if accepted else 'restore_reject']+=1
            reachable_order=next((seq for seq in orders(nodes,es['actor']|es['counter']) if replay(m,s,seq)),None)
            reached=reachable_order is not None; counts['reachable']+=reached
            if reached and not f: counts['reachable_graph_reject']+=1; wh.setdefault('reachable_graph_reject',s)
            continued=bool(reached and replay(m,s,reachable_order,restart=True))
            if reached and not continued: counts['reachable_continuation_failure']+=1; wh.setdefault('reachable_continuation_failure',s)
            raw.write(canonical(dict(policy=p,snapshot=s,accepted=accepted,feasible=f,reachable=reached,continued=continued,order=reachable_order))+'\n')
            if reached and not accepted: counts['reachable_restore_reject']+=1; wh.setdefault('reachable_restore_reject',s)
            if accepted:
                counts['restore_and_feasible']+=f
                if f and not reached: counts['feasible_accepted_unreachable']+=1; wh.setdefault('feasible_accepted_unreachable',s)
                for i in range(32):
                    subset={k for j,k in enumerate(KINDS) if i & (1<<j)}; ee=set().union(*(es[k] for k in subset)); ok=feasible(nodes,ee); masks[str(i)]+=ok
                    if ok and not f and len(subset)==4:
                        missing=next(iter(full-subset)); ab[missing]+=1; wh.setdefault('ablate_'+missing,s)
        rows[p]={'counts':counts,'ablation_extra_accepts':ab,'mask_accept_counts':masks}; witnesses[p]=wh
        print(p,canonical(rows[p]),flush=True)
    raw.close()
    result={'raw_sha256':hashlib.sha256(Path(out).with_suffix('.jsonl').read_bytes()).hexdigest(),'domain':'mixed fixed seeds; enumerated mutations, not universal reachability','classes':KINDS,'rows':rows,'witnesses':witnesses,'production_authorized':False,'winner':None}; Path(out).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n'); return result

if __name__=='__main__': run(load(),sys.argv[1])
