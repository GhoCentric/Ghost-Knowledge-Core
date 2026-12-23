"""Bounded requirement change experiment with an independent explicit trace."""
import ast
import copy
import difflib
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time
import collections
import run_study as old
from ghost_stage2 import Ghost
from conventional_stage2 import Conventional
from policy_stage2 import Policy
from stage2_corpus import CASES, FACTS, FACTIONS, BRIDGES

CLASSES={'ghost':Ghost,'conventional':Conventional}
REPEATS=9
ROOT=Path(__file__).resolve().parent

def run(name, backend):
    cls=CLASSES[backend]
    obj=cls(FACTS)
    policy=Policy(FACTIONS,BRIDGES)
    labels={}; expected={}; facts=set(FACTS); trace=[]; times=collections.defaultdict(list); counts=collections.Counter()
    actors=sorted(set(FACTIONS)|{'uninformed'})
    def timed(kind, call, *args, **kw):
        start=time.perf_counter_ns()
        try:
            return call(*args,**kw)
        finally:
            times[kind].append(time.perf_counter_ns()-start)
    for n,(op,rawargs,rawkw,want) in enumerate(CASES[name],1):
        ctx=f'{name}/{backend}/{n}/{op}'
        args=list(copy.deepcopy(rawargs)); kw=copy.deepcopy(rawkw)
        if op=='policy':
            timed('policy',policy.set_bridge,*args)
            counts['policy_changes']+=1
        elif op=='scope':
            actor,fact=args
            actual=timed('scoped_view',obj.scoped_view,actor,fact)
            assert [r['id'] for r in actual]==[labels[k] for k in want],ctx
        elif op=='roundtrip':
            raw=timed('save',obj.dump)
            fresh=cls(FACTS)
            timed('restore',fresh.restore,raw)
            obj=fresh
            assert obj.dump()==raw,ctx
            counts['roundtrips']+=1
        elif op=='register':
            before=obj.dump()
            try:
                timed('register',obj.register,*args)
            except obj.error:
                assert want is False and obj.dump()==before,ctx
                counts['register_reject']+=1
            else:
                assert want is True,ctx
                facts.add(args[0])
                counts['registered']+=1
        elif op=='blocked':
            before=obj.dump()
            assert not timed('policy',policy.permits,*args[:2]),ctx
            assert obj.dump()==before,ctx
            counts['policy_blocked']+=1
        else:
            if op=='report':
                assert timed('policy',policy.permits,*args[:2]),ctx
                fact=expected[args[2]]['fact']
                args[2]=labels[args[2]]
            else:
                fact=kw.get('fact','route')
            if 'fields' in kw:
                kw['fields']={labels[k]:v for k,v in kw['fields'].items()}
            before=obj.dump() if want is None else None
            try:
                rid=timed(op,getattr(obj,op),*args,**kw)
            except obj.error:
                assert want is None and obj.dump()==before,ctx
                counts['ledger_reject']+=1
            else:
                assert want is not None,ctx
                if isinstance(want,str):
                    assert rid==labels[want],ctx
                    counts['retry']+=1
                else:
                    key,owner,payload,speaker,parent,invalid=want
                    assert rid not in labels.values(),ctx
                    labels[key]=rid
                    expected[key]=dict(owner=owner,fact=fact,details=copy.deepcopy(payload),
                                        current_details=copy.deepcopy(payload),source_actor=speaker,source_record=parent)
                    for target,field in invalid:
                        del expected[target]['current_details'][field]
                    counts['new_records']+=1
        inverse={v:k for k,v in labels.items()}
        state={}
        for actor in actors:
            history=timed('history',obj.history,actor)
            h=[dict(id=inverse[r['id']],details=r['details'],current_details=r['current_details'],
                    source_actor=r['source_actor'],source_record=inverse[r['source_record']] if r['source_record'] is not None else None)
               for r in history]
            w=[dict(id=k,**{f:v for f,v in r.items() if f not in ('owner','fact')})
               for k,r in expected.items() if r['owner']==actor]
            assert h==w,ctx+' history '+actor
            actual=timed('view',obj.view,actor)
            v=[dict(id=inverse[r['id']],details=r['details']) for r in actual]
            assert v==[dict(id=r['id'],details=r['current_details']) for r in w if r['current_details']],ctx+' view '+actor
            filtered={}
            for fact in sorted(facts|{'unknown'}):
                rows=timed('scoped_view',obj.scoped_view,actor,fact)
                got=[dict(id=inverse[r['id']],details=r['details']) for r in rows]
                wanted=[dict(id=k,details=r['current_details']) for k,r in expected.items()
                        if r['owner']==actor and r['fact']==fact and r['current_details']]
                assert got==wanted,ctx+' scope '+actor+'/'+fact
                filtered[fact]=got
            state[actor]=dict(history=h,view=v,scoped=filtered)
        trace.append(old.digest([state,sorted(facts),sorted(policy.bridges),dict(counts)]))
    return {'trace':trace,'counts':dict(counts),'timings_ns':dict(times),'records':len(labels)}

def stats(backend):
    base=ROOT/(backend+'_extended.py')
    extension=ROOT/(backend+'_stage2.py')
    # Count reliance on inherited code, as well as new module; no hiding base code.
    a,b=old.source_stats(base),old.source_stats(extension)
    return dict(base=a,added_module=b,cumulative_ast=a['ast_statements']+b['ast_statements'],
                cumulative_decision_proxy=a['decision_proxy']+b['decision_proxy'])

def regress():
    saved=old.CLASSES[1]
    old.CLASSES[1]=CLASSES
    try:
        for name in old.CASES:
            results=[old.run(name,b) for b in CLASSES]
            assert all(results[0][k]==results[1][k] for k in ('trace','counts','final_records')),name
    finally:
        old.CLASSES[1]=saved
    # Direct comparison against original Stage 1 adapters as well.
    for name in old.CASES:
        for b in CLASSES:
            before=old.run(name,b)
            old.CLASSES[1]=CLASSES
            try:
                after=old.run(name,b)
            finally:
                old.CLASSES[1]=saved
            assert all(before[k]==after[k] for k in ('trace','counts','final_records')),name
    print('STAGE1_EXTENSION_REGRESSION=PASS 4_CASES BOTH_BACKENDS')

def main(out):
    out.mkdir(exist_ok=True)
    regress()
    result={'sources':{b:stats(b) for b in CLASSES},'shared_policy':old.source_stats(ROOT/'policy_stage2.py'),
            'cases':{},'repeats':REPEATS,'winner':None,'limits':[
                'Bounded string fields; trusted same-version saves; no hostile validation or migration.',
                'Ghost scoped view uses detached public snapshot plus actor current view; alternative host index not measured.',
                'Conventional uses local record map. Shared host policy is not a Ghost advantage.',
                'Host policy is retained by host across backend save/restore; policy persistence not tested.',
                'Scoped queries after each step are deliberate inspection workload; not gameplay FPS.',
                'No developer time or universal complexity/performance inference. Source counts exclude separately reported underlying library.']}
    for name in CASES:
        raw={b:[] for b in CLASSES}
        signatures={}
        for i in range(REPEATS):
            for b in (tuple(CLASSES) if i%2==0 else tuple(reversed(CLASSES))):
                r=run(name,b)
                sig={k:r[k] for k in ('trace','counts','records')}
                if b in signatures: assert signatures[b]==sig
                signatures[b]=sig
                raw[b].append(r)
            assert signatures['ghost']==signatures['conventional'],name
        metrics={}
        for b,runs in raw.items():
            metrics[b]={'median_total_ns':statistics.median(sum(sum(x) for x in r['timings_ns'].values()) for r in runs),
                        'median_operation_ns':{k:statistics.median(sum(r['timings_ns'][k]) for r in runs) for k in runs[0]['timings_ns']},
                        'operation_calls':{k:len(v) for k,v in runs[0]['timings_ns'].items()}}
        result['cases'][name]={'semantic':signatures['ghost'],'metrics':metrics,'raw':raw}
        print('CASE='+name+' '+json.dumps({b:metrics[b]['median_total_ns']/1e6 for b in CLASSES}))
    (out/'stage2_result.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print('STAGE2_ORACLE_PARITY=PASS')

if __name__=='__main__':
    main(Path(sys.argv[1]))
