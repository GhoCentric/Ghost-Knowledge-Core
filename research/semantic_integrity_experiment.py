"""Deterministic semantic probes; no production edits or policy selection."""
import copy, hashlib, itertools, json, sys, types
from pathlib import Path
from research.hardening_forensics import source_for, POLICIES
from research.semantic_integrity import identity, subset, equivalence_witness
HASHES=('66b3587ed9f4b09ed10897ba66b95b662f84119286e1f6c2faefc34a044c11ae','383c3405d79de03b9fc8d2bff6fa1a90643c4d718470bc76e46d27ee6d502898','172d941a068a90b067d4112e1acb0d95e4374088cd13123ae318fb769be4751c','231ced739f166550da7cbd614262192dfd3e5a7621012af0d2ebff7c76d85e55','51f5c535cbcaf20a392100ff7bb498f7406bcbd8c99b2c9b7f414079e7274d6b','2810fe1d0163160b4ea6bc628a969e1d4e859643a55e47317ea4c4eace605c77')
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x): return hashlib.sha256(canonical(x).encode()).hexdigest()
def load():
    src=Path('ghost_knowledge/core.py').read_text(); out={}
    for p,h in zip(POLICIES,HASHES):
        s=source_for(src,p); assert hashlib.sha256(s.encode()).hexdigest()==h,p
        m=types.ModuleType('chrono_v2_'+p); sys.modules[m.__name__]=m; exec(compile(s,m.__name__,'exec'),m.__dict__); out[p]=m
    return out


def world(m):
    w=m.KnowledgeWorld(); w.fact('f',subject='s',predicate='p',value='truth'); return w


def outcome(m, fn):
    try: return {'accepted': True, 'value': fn()}
    except m.KnowledgeError as e: return {'accepted': False, 'error': str(e)}


def payload_rows(m):
    values=[None,False,True,0,1,0.0,1.0,-0.0,'1',[],[True],[1],{}, {'a':True},{'a':1},{'a':1,'b':2}]
    for i,j,shape in itertools.product(range(len(values)),range(len(values)),('scalar','nested','array')):
        a,b=values[i],values[j]
        if shape=='nested': a,b={'nested':a},{'nested':b}
        if shape=='array': a,b=[a],[b]
        source,request={'x':a},{'x':b}
        w=world(m); rid=w.observe('a','f',details=source); before=w.snapshot()
        result=outcome(m,lambda:w.report('a','b',rid,details=request))
        if not result['accepted']: assert identity(w.snapshot())==identity(before)
        # Restore independently of public admission by mutating a genuine delivery.
        q=world(m); src=q.observe('a','f',details=source); rep=q.report('a','b',src); s=q.snapshot(); s['records'][rep]['details']=request
        restored=outcome(m,lambda:identity(m.KnowledgeWorld.restore(s).snapshot())==identity(s))
        yield dict(family='payload',shape=shape,source=source,request=request,strict_subset=subset(request,source),runtime=result,restore=restored)


def equivalence_rows(m):
    for target_kind, late in itertools.product(('plain','field','whole'),(False,True)):
        w=world(m); a=w.observe('a','f',details={'x':2,'y':3}); d=w.observe('d','f',details={'x':2,'y':3}); old=w.observe('b','f',details={'x':1,'y':1})
        kw={'supersedes_fields':{old:['x','y']}} if target_kind=='field' else {'supersedes':[old]} if target_kind=='whole' else {}
        target=w.report('a','b',a,**kw)
        if late: w.observe('b','f',details={'x':4,'y':4},supersedes=[target])
        plain=w.report('d','b',d); base=w.snapshot()
        for eq in (None,old,target,plain):
            s=copy.deepcopy(base); s['records'][plain]['equivalent_to']=eq
            result=outcome(m,lambda:identity(m.KnowledgeWorld.restore(s).snapshot())==identity(s))
            yield dict(family='equivalence',target_kind=target_kind,late=late,snapshot=s,witness=equivalence_witness(s,plain),restore=result)
        if target_kind=='field':
            # Different requested subsets can produce the identical stored record.
            histories=[]
            for fields in (['x'],['y'],['x','y']):
                q=m.KnowledgeWorld.restore(base); req={old:fields}; before=q.snapshot(); rid=q.report('d','b',d,supersedes_fields=req); after=q.snapshot()
                retry=q.report('d','b',d,supersedes_fields=req); assert retry==rid and identity(q.snapshot())==identity(after)
                restarted=m.KnowledgeWorld.restore(after); assert restarted.report('d','b',d,supersedes_fields=req)==rid and identity(restarted.snapshot())==identity(after)
                histories.append(dict(request=req,id=rid,snapshot=after,append=identity(before)!=identity(after)))
            yield dict(family='collision',late=late,histories=histories,distinct_requests=len({identity(h['request']) for h in histories}),distinct_snapshots=len({identity(h['snapshot']) for h in histories}))
            # Equivalent-first vs plain-first distinguishes request order behavior.
            q=world(m); a=q.observe('a','f',details={'x':2,'y':3}); d=q.observe('d','f',details={'x':2,'y':3}); old=q.observe('b','f',details={'x':1,'y':1}); target=q.report('a','b',a,supersedes_fields={old:['x','y']})
            if late: q.observe('b','f',details={'x':4,'y':4},supersedes=[target])
            eq=q.report('d','b',d,supersedes_fields={old:['x']}); before=q.snapshot(); plain=q.report('d','b',d)
            yield dict(family='delivery_identity',late=late,equivalent_id=eq,plain_id=plain,unchanged=identity(before)==identity(q.snapshot()),snapshot=q.snapshot())


def run(path):
    totals={}; witnesses={}; raw=path.with_suffix('.jsonl')
    with raw.open('w') as f:
        for policy,m in load().items():
            counts={k:0 for k in ('payload','runtime_strict_disagreement','restore_strict_disagreement','equivalence','accepted_without_witness','rejected_with_witness','collision','request_collision','delivery_identity','plain_equivalent_collision')}
            for row in itertools.chain(payload_rows(m),equivalence_rows(m)):
                family=row['family']; counts[family]+=1; labels=[]
                if family=='payload':
                    for kind in ('runtime','restore'):
                        if row[kind]['accepted']!=row['strict_subset']: labels.append(kind+'_strict_disagreement')
                elif family=='equivalence':
                    if row['restore']['accepted'] and not row['witness']: labels.append('accepted_without_witness')
                    if not row['restore']['accepted'] and row['witness']: labels.append('rejected_with_witness')
                elif family=='collision' and row['distinct_snapshots']<row['distinct_requests']: labels.append('request_collision')
                elif family=='delivery_identity' and row['equivalent_id']==row['plain_id']: labels.append('plain_equivalent_collision')
                for label in labels:
                    counts[label]+=1; witnesses.setdefault(policy,{}).setdefault(label,row)
                f.write(identity(dict(policy=policy,labels=labels,**row))+'\n')
            totals[policy]=counts
            print(policy,identity(counts))
    result=dict(experiment='semantic_integrity_v1',rows=totals,witnesses=witnesses,raw_sha256=hashlib.sha256(raw.read_bytes()).hexdigest(),winner=None,production_authorized=False,limitations=['Strict numeric serialization is a provisional identity policy, not a constitutional decision.','Local equivalence witness is necessary only; not a complete replay oracle.','Request collisions do not establish a defect unless exact request identity is required.','Finite payload and correction families; no general proof.'])
    path.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')


if __name__=='__main__': run(Path(sys.argv[1]))
