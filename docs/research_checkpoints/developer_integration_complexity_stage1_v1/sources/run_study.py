"""Deterministic bounded integration study. The independent expected effects
are frozen separately in corpus.py. Timings are paired telemetry only."""
import ast
import collections
import copy
import difflib
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time
import tracemalloc
from corpus import CASES, DECISIONS
from host_policy import decide
from ghost_base import Ghost as GhostBase
from conventional_base import Conventional as conventionalBase
from ghost_extended import Ghost as GhostExtended
from conventional_extended import Conventional as ConventionalExtended
from ghost_knowledge_preview import KnowledgeError, KnowledgeWorld

ROOT = Path(__file__).resolve().parent
CLASSES = {0: {'ghost':GhostBase,'conventional':conventionalBase},
           1: {'ghost':GhostExtended,'conventional':ConventionalExtended}}
REPEATS = 9

def check(condition, message):
    if not condition:
        raise AssertionError(message)

def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def run(case, backend, verify=True):
    stage,facts,commands = CASES[case]
    cls=CLASSES[stage][backend]
    start=time.perf_counter_ns()
    obj=cls(facts) if stage else cls()
    init=time.perf_counter_ns()-start
    error=KnowledgeError if backend=='ghost' else obj.error
    labels={}; expected={}; measured=collections.defaultdict(list); snapshots=[]; save_sizes=[]
    actors=sorted(
        {result[1] for _,_,_,result in commands if isinstance(result,tuple)} | {'uninformed'})
    counters=collections.Counter()
    for index,(method,rawargs,rawkw,result) in enumerate(commands):
        args=list(copy.deepcopy(rawargs))
        kw=copy.deepcopy(rawkw)
        context=f'{case}/{backend}/{index+1}/{method}'
        if method=='roundtrip':
            t=time.perf_counter_ns(); raw=obj.dump(); measured['save'].append(time.perf_counter_ns()-t)
            t=time.perf_counter_ns(); fresh=cls(facts) if stage else cls(); fresh.restore(raw); obj=fresh; measured['restore'].append(time.perf_counter_ns()-t)
            save_sizes.append(len(raw))
            if verify:
                check(obj.dump()==raw,context+': nonexact restore')
            counters['roundtrip']+=1
        else:
            if method=='report':
                args[2]=labels[args[2]]
            if 'replace' in kw:
                kw['replace']=labels[kw['replace']]
            if 'fields' in kw:
                kw['fields']={labels[k]:v for k,v in kw['fields'].items()}
            previous=obj.dump() if verify and result is None else None
            t=time.perf_counter_ns()
            try:
                rid=getattr(obj,method)(*args,**kw)
            except error:
                measured['reject'].append(time.perf_counter_ns()-t)
                check(result is None,context+': unexpected rejection')
                if verify:
                    check(obj.dump()==previous,context+': rejection mutated state')
                counters['reject']+=1
            else:
                measured[method].append(time.perf_counter_ns()-t)
                check(result is not None,context+': invalid operation accepted')
                if isinstance(result,str):
                    check(labels[result]==rid,context+': retry changed identity')
                    counters['retry']+=1
                else:
                    label,owner,payload,speaker,parent,invalid=result
                    check(rid not in labels.values(),context+': new record identity reused')
                    labels[label]=rid
                    expected[label]=dict(owner=owner,details=copy.deepcopy(payload),
                                         current_details=copy.deepcopy(payload),
                                         source_actor=speaker,source_record=parent)
                    for target,field in invalid:
                        del expected[target]['current_details'][field]
                    counters['new_record']+=1
        if verify:
            inverse={v:k for k,v in labels.items()}
            actual={}
            for actor in actors:
                t=time.perf_counter_ns(); rows=obj.history(actor); measured['history'].append(time.perf_counter_ns()-t)
                history=[dict(id=inverse[r['id']],details=r['details'],current_details=r['current_details'],
                              source_actor=r['source_actor'],source_record=inverse[r['source_record']] if r['source_record'] is not None else None)
                         for r in rows]
                wanted=[dict(id=k,**{f:v for f,v in r.items() if f!='owner'})
                        for k,r in expected.items() if r['owner']==actor]
                check(history==wanted,context+': history '+actor)
                t=time.perf_counter_ns(); current=obj.view(actor); measured['view'].append(time.perf_counter_ns()-t)
                view=[dict(id=inverse[r['id']],details=r['details']) for r in current]
                check(view==[dict(id=r['id'],details=r['current_details']) for r in wanted if r['current_details']],
                      context+': current view '+actor)
                actual[actor]={'history':history,'view':view}
            decisions=[]
            for actor,field,wanted_action in DECISIONS[case].get(index+1,[]):
                decision=decide(actual[actor]['view'],field)
                check(decision==wanted_action,context+': host decision '+actor+'/'+field)
                decisions.append([actor,field,decision])
                counters['host_decision']+=1
            snapshots.append(digest([actual,decisions]))
        else:
            for actor in actors:
                obj.history(actor); obj.view(actor)
    return dict(init_ns=init, counts=dict(counters), timings_ns=dict(measured),
                sizes_bytes=save_sizes, trace=snapshots, final_records=len(labels))

def source_stats(path):
    s=path.read_text(); nodes=list(ast.walk(ast.parse(s)))
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                nonblank_noncomment=sum(bool(l.strip()) and not l.lstrip().startswith('#') for l in s.splitlines()),
                ast_statements=sum(isinstance(n,ast.stmt) for n in nodes),
                decision_proxy=sum(isinstance(n,(ast.If,ast.For,ast.While,ast.IfExp,ast.ExceptHandler,ast.BoolOp,ast.comprehension)) for n in nodes))

def summarize(samples):
    med=lambda xs:statistics.median(xs)
    keys=sorted(samples[0]['timings_ns'])
    totals=[sum(sum(v) for v in x['timings_ns'].values()) for x in samples]
    return dict(median_total_ns=med(totals),median_init_ns=med([x['init_ns'] for x in samples]),
                operation_median_total_ns={k:med([sum(x['timings_ns'][k]) for x in samples]) for k in keys},
                median_save_bytes=med(samples[0]['sizes_bytes']))

def raw_order_witness():
    # Raw API treats field list order as part of exact request identity;
    # reordered delivery can be equivalent, not a duplicate current record.
    w=KnowledgeWorld()
    w.fact('f',subject='courier',predicate='sector',value='east')
    a=w.observe('a','f',details={'direction':'west','coat':'blue'})
    b=w.report('a','b',a)
    a2=w.observe('a','f',details={'direction':'east','coat':'gray'})
    first=w.report('a','b',a2,supersedes_fields={b:['direction','coat']})
    second=w.report('a','b',a2,supersedes_fields={b:['coat','direction']})
    history=w.view('b',include_status=True).items
    active=w.view('b',current_only=True).items
    check(first!=second and len(active)==1 and history[-1]['equivalent_to']==first,
          'raw order witness changed')
    return {'first':first,'reordered':second,'equivalent_to':history[-1]['equivalent_to'],
            'history_records':len(history),'current_records':len(active),
            'interpretation':'raw exact request order distinction; host normalizes order on both sides'}

def main(out):
    out.mkdir(exist_ok=True)
    report={'schema':1,'winner':None,'production_promotion':False,'distribution_authorized':False,
            'repeats':REPEATS,'sources':{},'cases':{},'raw_order_witness':raw_order_witness(),
            'limits':['scripted human/AI-authored implementations; no human effort inference',
                      'string-valued payloads; explicit fact registration; trusted same-version saves',
                      'no generalized equivalence/whole correction, hostile-save or migration comparison',
                      'unordered correction fields normalized by both extended adapters; raw Ghost order witness preserved',
                      'history and view after every command; instrumentation and oracle between timed calls; restore includes fresh constructor',
                      'no workload scaling claim; traced peak includes harness/expected-effect bookkeeping']}
    for backend in ('ghost','conventional'):
        before=ROOT/(backend+'_base.py'); after=ROOT/(backend+'_extended.py')
        a,b=before.read_text().splitlines(),after.read_text().splitlines()
        diff=list(difflib.unified_diff(a,b,fromfile=before.name,tofile=after.name,lineterm=''))
        (out/(backend+'_change.diff')).write_text('\n'.join(diff)+'\n')
        canonical_before=ast.unparse(ast.parse(before.read_text())).splitlines()
        canonical_after=ast.unparse(ast.parse(after.read_text())).splitlines()
        canonical_diff=list(difflib.unified_diff(canonical_before,canonical_after,lineterm=''))
        (out/(backend+'_canonical_change.diff')).write_text('\n'.join(canonical_diff)+'\n')
        report['sources'][backend]={'base':source_stats(before),'extended':source_stats(after),
                                    'canonical_added_lines':sum(x.startswith('+') and not x.startswith('+++') for x in canonical_diff),
                                    'canonical_deleted_lines':sum(x.startswith('-') and not x.startswith('---') for x in canonical_diff),
                                    'added_lines':sum(x.startswith('+') and not x.startswith('+++') for x in diff),
                                    'deleted_lines':sum(x.startswith('-') and not x.startswith('---') for x in diff)}
    report['sources']['preview_library']={p.name:source_stats(p) for p in sorted((ROOT/'ghost_knowledge_preview').glob('*.py'))}
    report['sources']['shared_corpus']=source_stats(ROOT/'corpus.py')
    report['sources']['shared_host_policy']=source_stats(ROOT/'host_policy.py')
    report['sources']['shared_runner']=source_stats(ROOT/'run_study.py')
    for case in CASES:
        samples={b:[] for b in ('ghost','conventional')}
        first={}
        for repeat in range(REPEATS):
            order=('ghost','conventional') if repeat%2==0 else ('conventional','ghost')
            for backend in order:
                result=run(case,backend)
                signature={k:result[k] for k in ('counts','trace','final_records')}
                if backend in first:
                    check(signature==first[backend],case+': nondeterministic output')
                first[backend]=signature
                samples[backend].append(result)
            check(first['ghost']==first['conventional'],case+': parity mismatch')
        peaks={}
        for backend in ('ghost','conventional'):
            tracemalloc.start()
            run(case,backend,verify=False)
            _,peaks[backend]=tracemalloc.get_traced_memory()
            tracemalloc.stop()
        report['cases'][case]=dict(semantic=first['ghost'], metrics={b:summarize(xs) for b,xs in samples.items()},
                                   traced_peak_bytes=peaks, raw=samples)
    check(report['cases']['baseline_frozen']['semantic']==report['cases']['baseline_regression_extended']['semantic'],
          'expanded implementations changed frozen baseline')
    (out/'result.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('ORACLE_AND_MATCHED_PARITY=PASS')
    print('RAW_FIELD_ORDER_WITNESS=REPRODUCED ADAPTER_CANONICALIZATION=BOTH')
    for name,r in report['cases'].items():
        a,b=(r['metrics'][k] for k in ('ghost','conventional'))
        print(f"CASE={name} steps={len(r['semantic']['trace'])} records={r['semantic']['final_records']} "
              f"reject={r['semantic']['counts'].get('reject',0)} median_total_ms={a['median_total_ns']/1e6:.3f}/{b['median_total_ns']/1e6:.3f} "
              f"peak_KiB={r['traced_peak_bytes']['ghost']/1024:.1f}/{r['traced_peak_bytes']['conventional']/1024:.1f}")
    for b in ('ghost','conventional'):
        s=report['sources'][b]
        print(f"SOURCE={b} ast={s['base']['ast_statements']}->{s['extended']['ast_statements']} "
              f"added={s['added_lines']} deleted={s['deleted_lines']}")
    print('REUSE=EXACT_SAME_EXTENDED_BACKENDS_FOR_TRANSFER')
    print('WINNER=NONE HUMAN_DEVELOPER_EFFORT=UNMEASURED')

if __name__=='__main__':
    main(Path(sys.argv[1]))
