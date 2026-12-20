"""Research-only compatibility matrix over real release code and six frozen policies."""
import json
import sys
import types
from collections import Counter
from copy import deepcopy
from pathlib import Path
from research.hardening_forensics import POLICIES, source_for
from research.structural_integrity_experiment import HASHES, canonical, digest
from research.migration_integrity import legacy_projection, erased_relations, rollback_status

RELEASE_SHA='bb19bc4f0c91d8f63be84c3f4b9c41b4c215752c185bf38401a4ecf16c5c929f'
NAMES=('release_v0_0_12',)+tuple(POLICIES)
SCENARIOS=('plain','relay_subset','retry','conflict','whole','partial','multi_fields',
           'field_sequence','field_then_whole','whole_then_field','same_event','equivalent','mixed_targets')
ACTORS=('a','b','c','d','e','post','post2','unaware')


def load(source,name):
    m=types.ModuleType('migration_'+name)
    sys.modules[m.__name__]=m
    exec(compile(source,m.__name__,'exec'),m.__dict__)
    return m


def fingerprint(value):
    return digest(canonical(value).encode())


def views(world):
    return {a:{str(current):world.view(a,current_only=current,include_status=True).as_dict()
               for current in (False,True)} for a in ACTORS}


def emit(module,scenario):
    w=module.KnowledgeWorld()
    w.fact('f',subject='player',predicate='cloak',value='blue')
    w.fact('g',subject='player',predicate='location',value={'x':5})
    a=w.observe('a','f',details={'x':2,'y':3})
    d=w.observe('d','f',details={'x':2,'y':3})
    old=w.observe('b','f',details={'x':1,'y':1})
    w.observe('b','g',details={'x':5})
    c=w.report('a','c',a)
    w.report('c','e',c,details={'x':2})
    operations=[]
    def step(name,*args,**kwargs):
        before=canonical(w.snapshot())
        try:
            value=getattr(w,name)(*args,**kwargs)
            result={'status':'accepted','id':value}
        except module.KnowledgeError as e:
            result={'status':'knowledge_error','error':str(e)}
        except Exception as e:
            result={'status':'unexpected_exception','exception':type(e).__name__,'error':str(e)}
        result['unchanged']=canonical(w.snapshot())==before
        operations.append(dict(name=name,args=args,kwargs=kwargs,result=result))
    def correction(**kwargs):
        step('observe','b','f',details={'x':2,'y':3},**kwargs)
    field={old:['x']}
    if scenario=='relay_subset':
        step('report','a','b',a,details={'x':2})
    elif scenario=='retry':
        step('report','a','c',a)
    elif scenario=='conflict':
        step('observe','b','f',details={'x':9,'y':9})
    elif scenario=='whole':
        correction(supersedes=[old])
    elif scenario=='partial':
        correction(supersedes_fields=field)
    elif scenario=='multi_fields':
        correction(supersedes_fields={old:['x','y']})
    elif scenario=='field_sequence':
        correction(supersedes_fields=field)
        correction(supersedes_fields={old:['y']})
    elif scenario=='field_then_whole':
        correction(supersedes_fields=field)
        correction(supersedes=[old])
    elif scenario=='whole_then_field':
        correction(supersedes=[old])
        correction(supersedes_fields=field)
    elif scenario=='same_event':
        correction(supersedes=[old],supersedes_fields=field)
    elif scenario=='equivalent':
        step('report','a','b',a,supersedes_fields=field)
        step('report','d','b',d,supersedes_fields=field)
        step('report','d','b',d,supersedes_fields=field)
    elif scenario=='mixed_targets':
        extra=w.observe('b','f',details={'x':4,'y':4})
        correction(supersedes=[old],supersedes_fields={extra:['x']})
    elif scenario!='plain':
        raise ValueError(scenario)
    return w,operations


def save(world):
    # A real JSON serialization boundary, with canonical bytes for exact comparison.
    return json.loads(canonical(world.snapshot()))


def restore(module,state):
    raw=canonical(state)
    supplied=json.loads(raw)
    try:
        w=module.KnowledgeWorld.restore(supplied)
        s=save(w)
        detail=dict(status='accepted',exact=canonical(s)==raw,snapshot_sha256=fingerprint(s),
                    views_sha256=fingerprint(views(w)),erased_relations=erased_relations(state,s))
    except module.KnowledgeError as e:
        w=None
        detail=dict(status='knowledge_error',error=str(e))
    except Exception as e:
        w=None
        detail=dict(status='unexpected_exception',exception=type(e).__name__,error=str(e))
    detail['input_unchanged']=canonical(supplied)==raw
    return w,detail


def progress(world):
    before=save(world)
    first=world.report('a','post','obs_000001',details={'x':2})
    retry=world.report('a','post','obs_000001',details={'x':2})
    relay=world.report('post','post2',first)
    obs=world.observe('b','f',details={'x':8,'y':3})
    state=save(world)
    return dict(ids=[first,retry,relay,obs],retry_exact=first==retry,
                snapshot=state,views=views(world),
                records_added=len(state['records'])-len(before['records']))


def matrix_row(producer_name,consumer_name,scenario,producer,consumer,fixture,control):
    state=fixture['snapshot']
    w,up=restore(consumer,state)
    row=dict(family='v4_matrix',producer=producer_name,consumer=consumer_name,scenario=scenario,
             initial_sha256=fingerprint(state),upgrade=up,continued=None,rollback=None)
    if w is None:
        row['classification']=rollback_status(False,False,False,False)
        return row
    continued=progress(w)
    row['continued']=dict(exact=canonical(continued)==canonical(control),snapshot_sha256=fingerprint(continued['snapshot']),
                          ids=continued['ids'],retry_exact=continued['retry_exact'],records_added=continued['records_added'])
    back,down=restore(producer,continued['snapshot'])
    row['rollback']=down
    row['classification']=rollback_status(True,up['exact'],back is not None,down.get('exact',False))
    row['upgrade_views_exact']=up['views_sha256']==fingerprint(fixture['views'])
    if back is not None:
        row['rollback_views_exact']=down['views_sha256']==fingerprint(continued['views'])
    return row


def legacy_cases(release):
    # Generated release saves are real v4; the v1-v3 envelopes are explicitly synthetic.
    for version,case in ((1,'plain'),(2,'plain'),(2,'whole'),(3,'plain'),(3,'whole')):
        w,_=emit(release,case)
        s=save(w); s['snapshot_version']=version
        for r in s['records'].values():
            r.pop('supersedes_fields'); r.pop('equivalent_to')
            if version==1:
                r.pop('supersedes')
        yield f'v{version}_{case}_shape', 'synthetic_legacy_shape', s
    for version,case in ((1,'whole'),(1,'partial'),(1,'equivalent'),(2,'partial'),(2,'equivalent'),(3,'partial'),(3,'equivalent')):
        w,_=emit(release,case)
        s=save(w); s['snapshot_version']=version
        yield f'v{version}_{case}_extension','synthetic_legacy_extension',s


def legacy_row(name,family,consumer_name,module,s):
    expected=legacy_projection(s)
    w,result=restore(module,s)
    row=dict(family=family,case=name,consumer=consumer_name,restore=result,
             supplied_sha256=fingerprint(s),expected_normalized_sha256=fingerprint(expected),
             expected_erasure=erased_relations(s,expected),normalized_exact=False,continuation_exact=False)
    if w is not None:
        row['normalized_exact']=canonical(save(w))==canonical(expected)
        continued=progress(w)
        back,down=restore(module,continued['snapshot'])
        row['continuation_exact']=bool(back is not None and down['exact'] and
                                      down['views_sha256']==fingerprint(continued['views']))
    return row


def lifecycle(consumer_name,module,release,baseline):
    # Simulate deployment from clean release save, then create new history.
    initial,_=emit(release,'partial')
    backup=canonical(initial.snapshot())
    w,upgrade=restore(module,json.loads(backup))
    assert w is not None and upgrade['exact']
    before=canonical(w.snapshot())
    try:
        rid=w.observe('b','f',details={'x':2,'y':3},supersedes=['obs_000003'])
        operation={'status':'accepted','id':rid}
    except module.KnowledgeError as e:
        operation={'status':'knowledge_error','error':str(e)}
    operation['unchanged']=canonical(w.snapshot())==before
    post=progress(w)
    # Demonstrate rollback of the progressed save, and fallback to original backup.
    old,old_result=restore(release,post['snapshot'])
    base,base_result=restore(baseline,post['snapshot'])
    resumed,own_result=restore(module,post['snapshot'])
    old_backup,backup_result=restore(release,json.loads(backup))
    return dict(family='deployment',consumer=consumer_name,operation=operation,upgrade=upgrade,
                rollback_release=old_result,rollback_baseline=base_result,self_restore=own_result,
                original_backup_restore=backup_result,backup_sha256=digest(backup.encode()),
                progressed_sha256=fingerprint(post['snapshot']),
                records_since_backup=len(post['snapshot']['records'])-len(json.loads(backup)['records']),
                original_backup_unchanged=backup==canonical(initial.snapshot()),
                backup=json.loads(backup),progressed=post['snapshot'])


def run(output,historical_source):
    release_source=historical_source.read_text()
    assert digest(release_source.encode())==RELEASE_SHA
    source=Path('ghost_knowledge/core.py').read_text()
    modules={'release_v0_0_12':load(release_source,'release_v0_0_12')}
    hashes={'release_v0_0_12':RELEASE_SHA}
    assert len(POLICIES)==len(HASHES)==6
    for p,h in zip(POLICIES,HASHES):
        frozen=source_for(source,p); assert digest(frozen.encode())==h,p
        modules[p]=load(frozen,p); hashes[p]=h
    fixtures={}; controls={}; records=[]; totals={}; witnesses={}
    for name,m in modules.items():
        fixtures[name]={}; controls[name]={}
        for scenario in SCENARIOS:
            world,events=emit(m,scenario)
            for event in events:
                result=event['result']
                assert result['status']!='unexpected_exception',event
                if result['status']=='knowledge_error':
                    assert result['unchanged'],event
            fixtures[name][scenario]=dict(snapshot=save(world),views=views(world),events=events)
            controls[name][scenario]=progress(world)
    for producer in NAMES:
        for consumer in NAMES:
            for scenario in SCENARIOS:
                records.append(matrix_row(producer,consumer,scenario,modules[producer],modules[consumer],
                                          fixtures[producer][scenario],controls[producer][scenario]))
    release=modules['release_v0_0_12']
    legacy={}
    for name,family,s in legacy_cases(release):
        legacy[name]=s
        for consumer in NAMES:
            records.append(legacy_row(name,family,consumer,modules[consumer],s))
    for consumer in NAMES:
        records.append(lifecycle(consumer,modules[consumer],release,modules['baseline']))
    for name in NAMES:
        c=Counter()
        for row in records:
            if row['consumer']!=name:
                continue
            c[row['family']]+=1
            if row['family']=='v4_matrix':
                c[row['classification']]+=1
                if row['continued'] is not None and not row['continued']['exact']:
                    c['continuation_difference']+=1
                if row.get('upgrade_views_exact') is False or row.get('rollback_views_exact') is False:
                    c['view_difference']+=1
            elif row['family'].startswith('synthetic'):
                if row['restore'].get('erased_relations'):
                    c['synthetic_erasure_cases']+=1
                if row['normalized_exact'] and row['continuation_exact']:
                    c['synthetic_projection_exact']+=1
            else:
                c['deployment_whole_'+row['operation']['status']]+=1
                c['deployment_release_'+row['rollback_release']['status']]+=1
                c['deployment_self_'+row['self_restore']['status']]+=1
        totals[name]=dict(sorted(c.items()))
        print(name,canonical(totals[name]))
    raw=output.with_suffix('.jsonl')
    raw.write_text(''.join(canonical(row)+'\n' for row in records))
    saves=output.with_suffix('.saves.json')
    saves.write_text(canonical(dict(fixtures=fixtures,controls=controls,synthetic_legacy=legacy))+'\n')
    result=dict(experiment='migration_rollback_integrity_v1',rows=totals,
                source_hashes=hashes,release_commit='f8eef2a844aa271c90e5e3f6fbbc3f4e97c8a94e',
                raw_sha256=digest(raw.read_bytes()),saves_sha256=digest(saves.read_bytes()),
                deployment=[r for r in records if r['family']=='deployment'],
                winner=None,production_authorized=False,
                limitations=['Fixtures generated by actual historical v0.0.12 release code are v4, not recovered historical player saves.',
                             'Legacy v1-v3 fixtures are synthetic reconstructions; no authenticity or historical data-loss claim.',
                             'JSON snapshot migration and simulated rollback only; no filesystem deployment or real save mutation.',
                             'Finite operation histories and continuation; no universal compatibility guarantee.'])
    output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
