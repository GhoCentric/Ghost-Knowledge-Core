"""Compose known repairs, measure unresolved findings, never select a policy."""
import json
import sys
from pathlib import Path
from collections import Counter
from research.hardening_forensics import POLICIES, source_for
from research.structural_integrity_experiment import (
    HASHES, canonical, digest, corpus, permuted, restore_result)
from research.runtime_boundary_experiment import (
    PATCHED_HASHES, type_first, load_module, metrics, cases as runtime_cases, evaluate)
from research.integrated_qualification import guarded_world
from research.oracle_integrity import coordinates, schedule_allowed
from research.oracle_integrity_experiment import forced, restore_assertions, public_assertions
from research.chronology_integrity_v2_experiment import run as chronology_run
from research.semantic_integrity_experiment import payload_rows, equivalence_rows
from research.migration_integrity_experiment import (
    RELEASE_SHA, SCENARIOS, emit, save, views, progress, matrix_row, lifecycle, load)

VARIANTS=('restrict_boundary','restrict_graph','align_boundary','align_graph')
FAMILIES=('structural','runtime','oracle','semantic','migration','gameplay','retention')


def modules(source):
    frozen={}
    integrated={}
    costs={}
    for p,h,ph in zip(POLICIES,HASHES,PATCHED_HASHES):
        raw=source_for(source,p)
        assert digest(raw.encode())==h,p
        frozen[p]=load_module(raw,'integrated_frozen_'+p)
        if p not in ('restrict','align'):
            continue
        patched=type_first(raw)
        assert digest(patched.encode())==ph,p
        for mode in ('boundary','graph'):
            name=p+'_'+mode
            m=load_module(patched,'integrated_'+name)
            m.KnowledgeWorld=guarded_world(m,chronology=mode=='graph')
            integrated[name]=m
            costs[name]=metrics(patched)
    return frozen,integrated,costs


def structural(m,control):
    for name,family,s in corpus(control):
        for order,x in permuted(s):
            a=restore_result(m,x)
            b=restore_result(control,x)
            expected='accepted' if family=='valid' else 'knowledge_error'
            yield dict(family='structural',case=name,group=family,order=order,
                       input=x,actual=a,control=b,expected=expected,
                       passed=a['status']==expected and a['input_unchanged']
                       and (expected!='accepted' or a.get('exact',False)))


def runtime(m,control):
    for name,family,op,args in runtime_cases():
        a=evaluate(m,'direct',op,args)
        b=evaluate(control,'direct',op,args)
        status=a['result']['status']
        valid=family=='valid'
        policy=family=='policy'
        passed=(status==('accepted' if valid else 'knowledge_error') if not policy else a==b)
        passed=passed and a['arguments_unchanged'] and (valid or policy or a['unchanged'])
        passed=passed and all(a['continuation'][k] for k in
                              ('retry_exact','restore_exact','restart_continuation_exact'))
        if valid or family in ('relational','other_invalid','policy'):
            passed=passed and a==b
        else:
            # Rejected reference call must have the same observable post-state and
            # continuation as the same-policy reference, regardless of error text.
            passed=passed and all(a[k]==b[k] for k in ('before','after','continuation'))
        yield dict(family='runtime',case=name,group=family,operation=op,arguments=args,
                   actual=a,control=b,passed=bool(passed))


def correction(m,policy):
    for first,second in coordinates():
        r=restore_assertions(m,forced(first,second),not schedule_allowed(first,second,policy))
        t=public_assertions(m,first,second,policy)
        yield dict(family='oracle',first=first,second=second,restore=r,runtime=t,
                   passed=not r['failures'] and not any(x['failures'] for x in t))


def bool_number_difference(a,b):
    # Distinguish an actual JSON type substitution from numeric spellings.
    if isinstance(a, dict) and isinstance(b, dict):
        return any(k in b and bool_number_difference(v,b[k]) for k,v in a.items())
    if isinstance(a, list) and isinstance(b, list):
        return any(bool_number_difference(x,y) for x,y in zip(a,b))
    return ((type(a) is bool and type(b) in (int,float))
            or (type(b) is bool and type(a) in (int,float)))


def semantics(m):
    for row in payload_rows(m):
        yield dict(row,family='semantic',group='payload',
                   runtime_strict_difference=row['runtime']['accepted']!=row['strict_subset'],
                   runtime_bool_number_accepted=row['runtime']['accepted'] and bool_number_difference(row['request'],row['source']),
                   restore_bool_number_accepted=row['restore']['accepted'] and bool_number_difference(row['request'],row['source']),
                   restore_strict_difference=row['restore']['accepted']!=row['strict_subset'])
    for row in equivalence_rows(m):
        group=row['family']
        yield dict(row,family='semantic',group=group,
                   local_witness_difference=(row['restore']['accepted']!=row['witness']) if group=='equivalence' else False)


def migration(m,release,name):
    # V4-only adapter. A real v4 release source supplies saves (not historical
    # player fixtures). No legacy data is silently routed into this prototype.
    for pn,producer in (('release',release),(name,m)):
        for scenario in SCENARIOS:
            w,events=emit(producer,scenario)
            fixture=dict(snapshot=save(w),views=views(w),events=events)
            control=progress(w)
            for cn,consumer in (('release',release),(name,m)):
                row=matrix_row(pn,cn,scenario,producer,consumer,fixture,control)
                yield dict(row,family='migration',group='matrix')
    yield dict(lifecycle(name,m,release,release),family='migration',group='deployment')


def gameplay(m,policy):
    # One host-controlled witness interception story: no AI behavior or combat.
    world=m.KnowledgeWorld()
    world.fact('incident',subject='player',predicate='location',value='vault')
    original=world.observe('witness','incident',details={'location':'hall','cloak':'blue'})
    initial=world.report('witness','guard',original)
    downstream=world.report('guard','captain',initial)
    initial_captain=world.view('captain',include_status=True).as_dict()
    unknown=world.view('unaware',include_status=True).as_dict()
    revised=world.observe('witness','incident',details={'location':'yard','cloak':'blue'},
                          supersedes_fields={original:['location']})
    before=canonical(world.snapshot())
    try:
        world.report('witness','guard',[],details={'location':'yard'})
        invalid='accepted'
    except m.KnowledgeError:
        invalid='knowledge_error'
    rejected_atomic=canonical(world.snapshot())==before
    correction_id=world.report('witness','guard',revised,details={'location':'yard'},
                               supersedes_fields={initial:['location']})
    retry_before=canonical(world.snapshot())
    retry=world.report('witness','guard',revised,details={'location':'yard'},
                       supersedes_fields={initial:['location']})
    retry_exact=retry==correction_id and canonical(world.snapshot())==retry_before
    isolated=world.view('captain',include_status=True).as_dict()==initial_captain
    # Whole correction of a record that was partially corrected earlier.
    before=canonical(world.snapshot())
    try:
        whole=world.report('witness','guard',revised,supersedes=[initial])
        whole_status='accepted'
    except m.KnowledgeError:
        whole=None
        whole_status='knowledge_error'
    whole_atomic=whole_status=='accepted' or canonical(world.snapshot())==before
    saved=save(world)
    restarted=m.KnowledgeWorld.restore(saved)
    exact=canonical(restarted.snapshot())==canonical(saved)
    # Captain receives new knowledge exclusively at explicit host event.
    kwargs=dict(details={'location':'yard'},supersedes_fields={downstream:['location']})
    a=world.report('guard','captain',correction_id,**kwargs)
    b=restarted.report('guard','captain',correction_id,**kwargs)
    continuation=a==b and canonical(world.snapshot())==canonical(restarted.snapshot())
    captain=world.view('captain',current_only=True).as_dict()
    guard=world.view('guard',current_only=True).as_dict()
    checks=dict(invalid_controlled=invalid=='knowledge_error',rejected_atomic=rejected_atomic,
                retry_exact=retry_exact,downstream_isolated=isolated,whole_atomic=whole_atomic,
                whole_policy=whole_status==('accepted' if policy=='align' else 'knowledge_error'),
                restart_exact=exact,continuation_exact=continuation,
                captain_updated=any(i['details'].get('location')=='yard' for i in captain['items'])
                    and not any(i['details'].get('location')=='hall' for i in captain['items']),
                guard_updated=any(i['details'].get('location')=='yard' for i in guard['items'])
                    and not any(i['details'].get('location')=='hall' for i in guard['items']),
                unaware_unchanged=world.view('unaware',include_status=True).as_dict()==unknown,
                truth_not_global=world.truth('incident')['value']=='vault'
                    and all('vault' not in canonical(v) for v in (captain,guard,unknown)))
    return dict(family='gameplay',checks=checks,whole_status=whole_status,whole_id=whole,
                before_restart=saved,final=save(world),passed=all(checks.values()))


def retention(m):
    # Count actual persisted bytes under a deliberately repeated observation load.
    w=m.KnowledgeWorld()
    w.fact('f',subject='player',predicate='location',value='truth')
    for n in range(1,1001):
        w.observe('a','f',details={'location':n%10})
        if n in (100,1000):
            s=save(w)
            restored=m.KnowledgeWorld.restore(s)
            yield dict(family='retention',observations=n,records=len(s['records']),
                       snapshot_bytes=len(canonical(s).encode()),
                       passed=canonical(restored.snapshot())==canonical(s) and len(s['records'])==n)


def summarize(rows):
    c=Counter()
    for row in rows:
        f=row['family']
        c[f]+=1
        if 'passed' in row and not row['passed']:
            c[f+'_failure']+=1
        if f=='semantic':
            for k in ('runtime_strict_difference','restore_strict_difference','local_witness_difference',
                      'runtime_bool_number_accepted','restore_bool_number_accepted'):
                if row.get(k): c[k]+=1
            if row['group']=='collision' and row['distinct_snapshots']<row['distinct_requests']:
                c['request_collision']+=1
            if row['group']=='delivery_identity' and row['equivalent_id']==row['plain_id']:
                c['plain_equivalent_collision']+=1
        if f=='migration' and row['group']=='matrix':
            c['migration_'+row['producer']+'_to_'+row['consumer']+'_'+row['classification']]+=1
            if row['continued'] is not None and not (row['continued']['exact'] and row['continued']['retry_exact']):
                c['migration_continuation_difference']+=1
            if any(row.get(k) is False for k in ('upgrade_views_exact','rollback_views_exact')):
                c['migration_view_difference']+=1
            if any(x is not None and (x['status']=='unexpected_exception' or not x['input_unchanged'])
                   for x in (row['upgrade'],row['rollback'])):
                c['migration_boundary_failure']+=1
    return dict(sorted(c.items()))


def run(out,release_path):
    source=Path('ghost_knowledge/core.py').read_text()
    release_source=release_path.read_text()
    assert digest(release_source.encode())==RELEASE_SHA
    release=load(release_source,'integrated_release')
    frozen,mods,costs=modules(source)
    raw=out.with_suffix('.jsonl')
    summaries={}; witnesses={}; deployments={}; retention_rows={}
    with raw.open('w') as stream:
        for name,m in mods.items():
            policy=name.split('_')[0]
            rows=[]; first={}
            for group in (structural(m,frozen[policy]),runtime(m,frozen[policy]),correction(m,policy),
                          semantics(m),migration(m,release,name),(gameplay(m,policy),),retention(m)):
                for row in group:
                    rows.append(row)
                    stream.write(canonical(dict(variant=name,**row))+'\n')
                    if row.get('passed') is False:
                        first.setdefault(row['family'],row)
            summaries[name]=summarize(rows)
            witnesses[name]=first
            deployments[name]=next(r for r in rows if r['family']=='migration' and r['group']=='deployment')
            retention_rows[name]=[r for r in rows if r['family']=='retention']
            print('INTEGRATED',name,canonical(summaries[name]),flush=True)
    chrono=chronology_run(dict(baseline=frozen['baseline'],**mods),str(out.with_suffix('.chronology.json')))
    result=dict(experiment='integrated_candidate_qualification_v1',rows=summaries,witnesses=witnesses,
                deployments=deployments,retention=retention_rows,source_metrics=costs,
                shared_components={p:metrics(Path(p).read_text()) for p in (
                    'research/integrated_qualification.py','research/structural_integrity.py',
                    'research/chronology_integrity_v2.py')},
                chronology=chrono,raw_sha256=digest(raw.read_bytes()),winner=None,production_authorized=False,
                qualification='bounded research checkpoint; decisions and independent review pending',
                limitations=['Decoded JSON v4 adapter only; strict integer envelope is prospective.',
                             'Graph filter is necessary, not complete; semantic identity is not repaired.',
                             'No native C# port, gameplay product validation, performance budget or historical legacy claims.',
                             'Retention probes measure canonical bytes, not Python heap or production memory.',
                             'No automatic production promotion or winner.'])
    out.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
