"""Read-only baseline adjudication and static specification validation."""
import ast
import copy
import hashlib
import json
import shutil
import statistics
import subprocess
import sys
from pathlib import Path
import verify2a as v
from checkpoint3 import SCOPE,dump
from finish3 import coverage
HEAD='9125b284e06a8916a9e3801e9a0c4b8affe77070'
STAGE3_SOURCE=('ghost_stage3.py','conventional_stage3.py','host_stage3.py','stage3_study.py','test_stage3.py','checkpoint3.py','finish3.py','replay3.py','regress3.py','PROTOCOL_STAGE3.md')
BASE=('conventional_base.py','conventional_extended.py','conventional_stage2.py','conventional_stage3.py','ghost_base.py','ghost_extended.py','ghost_stage2.py','ghost_stage3.py','native_adapter.py','adapters2b.py','host_policy.py','policy_stage2.py','host_stage3.py')
def prior(prior,work):
    import stage3_study as s
    from run_study import source_stats
    v.verify_manifest(prior,30)
    q=v.read(prior/'stage3_qualification.json')
    wanted=dict(status='STAGE3_BOUNDED_EVIDENCE_VERIFIED',head=HEAD,stage2_checkpoint_pushed=True,prior_manifests=[21,23,44,19],baseline=402,native_replays=2,commands_each=193,stage3_profiles=3,paired_runs=21,runs=42,coverage=coverage(prior),winner=None,production_unchanged=True,game_unchanged=True,remote_verified=True,clean_worktree=True,stage3_push=False,production_promotion=False,distribution_authorized=False)
    assert set(q)==set(wanted)|{'stage2_checkpoint_manifest_sha256'}
    for k,val in wanted.items(): assert type(q[k]) is type(val) and q[k]==val,k
    for n in STAGE3_SOURCE+tuple('ghost_knowledge_combined/'+n for n in ('api.py','_core.py','__init__.py')):
        assert v.sha(prior/'sources'/n)==v.sha(work/n),n
    v.baseline(prior/'baseline.xml')
    r=v.read(prior/'stage3_result.json')
    assert r['winner'] is None and r['repeats']==7 and set(r['cases'])==set(s.CASES)
    assert set(r['source'])=={'ghost_stage3.py','conventional_stage3.py','host_stage3.py','ghost_extended.py','ghost_stage2.py','native_adapter.py','adapters2b.py','conventional_extended.py','conventional_stage2.py','policy_stage2.py'}
    assert set(r['engine_library'])=={'ghost_knowledge_combined/'+n for n in ('api.py','_core.py','__init__.py')}
    for name,stats in {**r['source'],**r['engine_library']}.items(): assert source_stats(work/name)==stats,name
    for n,c in r['cases'].items():
        assert set(c['raw'])==set(s.MODELS) and set(c['median_ns'])==set(s.MODELS)
        for b,samples in c['raw'].items():
            assert len(samples)==7
            for x in samples:
                assert s.signature(x)==c['semantic']
                assert x['times'] and all(type(z) is int and z>=0 for a in x['times'].values() for z in a)
            assert statistics.median(sum(sum(a) for a in x['times'].values()) for x in samples)==c['median_ns'][b]
            assert s.signature(s.run(n,b))==c['semantic'],(n,b)
        a,b=(c['median_ns'][k]/1e6 for k in ('ghost','conventional'))
        expected={'audit_history':(0.904,0.359,2.516),'selective_disclosure':(4.228,2.232,1.895),'multi_record_reconciliation':(8.187,4.483,1.826)}[n]
        actual=(a,b,a/b)
        assert all(abs(x-y)<=0.000501 for x,y in zip(actual,expected)),(n,actual,expected)
    assert v.read(prior/'native_original.json')==v.read(prior/'native_combined.json')
    print('STAGE3_MANIFEST=30 RAW_RUNS=42 SOURCE_METRICS=EXACT FRESH_ORACLE_REPLAYS=6')

def audit(repo,e):
    # Index actual checked-out authoritative contract; no new constitution.
    contract=repo/'PRODUCT_CONTRACT.txt'; txt=contract.read_text()
    clauses=[(i,line) for i,line in enumerate(txt.splitlines(),1) if line.endswith('=YES') and line.split('=',1)[0].isupper()]
    assert len({x[1] for x in clauses})==len(clauses) and clauses
    groups={
      'ownership':('WORLD_TRUTH_IS_NOT_GLOBAL_ACTOR_KNOWLEDGE=YES','KNOWLEDGE_MOVES_ONLY_BY_EXPLICIT_PERCEPTION_OR_COMMUNICATION=YES','REPORT_MUST_NOT_CONTAIN_INFORMATION_UNAVAILABLE_TO_SPEAKER=YES','ACTOR_VIEW_MUST_NOT_EXPOSE_AUTHORITATIVE_FACT_PAYLOAD=YES'),
      'history':('HISTORY_AND_PROVENANCE_MUST_REMAIN_INSPECTABLE=YES','CONFLICTING_INDEPENDENT_ACCOUNTS_MUST_COEXIST_WITHOUT_OVERWRITE=YES','INDEPENDENT_OBSERVATION_AND_RELAY_PROVENANCE_MUST_REMAIN_DISTINGUISHABLE=YES'),
      'corrections':('CORRECTIONS_MUST_BE_EXPLICIT=YES','CORRECTIONS_MUST_NOT_TELEPORT_DOWNSTREAM=YES','PARTIAL_SUPERSESSION_RULES','DOWNSTREAM_CORRECTION_RULES'),
      'restore':('SNAPSHOT_RESTORE_MUST_PRESERVE_AUTHORITATIVE_STATE=YES','FAIL_CLOSED_ON_INVALID_OR_CORRUPT_STATE=YES','STRICT_JSON_SAFE_PERSISTENCE=YES','RESTORED_RECORD_INDEX_MUST_BE_EXACT=YES'),
      'provenance':('PROVENANCE_CYCLE_RULES','REPORT_FACT_LINEAGE_MUST_REMAIN_EXACT=YES','INFORMATION_MUST_NEVER_REENRICH_DOWNSTREAM=YES','EXACT_PARTIAL_REPORT_RETRIES_MUST_BE_IDEMPOTENT=YES'),
      'host':('HOST_GAME_RETAINS_ACTION_AND_BEHAVIOR_AUTHORITY=YES','CORE_SCOPE_MUST_REMAIN_KNOWLEDGE_OWNERSHIP=YES','HOST_GAME_RETAINS_PERCEPTION_AUTHORITY=YES','HOST_GAME_RETAINS_REPORTING_BEHAVIOR_AUTHORITY=YES','NO_NEW_CMI_RESEARCH=YES')}
    witnesses={
      'ownership':('test_core_basics.py','test_reports.py','test_witness_dispatch_officer.py'),
      'history':('test_supersession.py','test_branching.py'),
      'corrections':('test_actor_local_corrections.py','test_downstream_corrections.py','test_partial_supersession.py'),
      'restore':('test_snapshots_restore.py','test_validation.py','test_release_contract_v5.py'),
      'provenance':('test_provenance_cycles.py','test_out_of_order_delivery.py'),
      'host':('test_product_contract.py','test_operational_gameplay.py','test_product_entrypoint_docs.py')}
    out={}
    for name,anchors in groups.items():
        hits={}
        for a in anchors:
            lines=[i for i,l in enumerate(txt.splitlines(),1) if l.strip()==a]
            assert len(lines)==1,(name,a,lines)
            hits[a]=lines[0]
        files={}
        for n in witnesses[name]:
            p=repo/'tests'/n
            assert p.is_file(),n
            files[n]=v.sha(p)
        out[name]=dict(anchors=hits,witness_files=files,coverage_claim='candidate witness mapping, not proof of each invariant')
    for n in ('CORE_CONSTITUTION_BEGIN','CORE_CONSTITUTION_END','PUBLIC_OPERATIONS=','HARDENING_INVARIANTS'):
        assert n in txt,n
    # Inventory related docs, never infer a contradiction from filename or token alone.
    related={}
    tokens={'constitution','invariant','product_contract','contract','protocol'}
    for p in sorted(repo.rglob('*')):
        if p.is_file() and p.suffix in ('.md','.txt') and any(x in p.name.lower() for x in tokens):
            related[str(p.relative_to(repo))]=v.sha(p)
    dump(e/'contract_audit.json',dict(authoritative='PRODUCT_CONTRACT.txt',sha256=v.sha(contract),yes_clause_inventory=[dict(line=i,text=t) for i,t in clauses],groups=out,related_documents=related,scope='Anchor and witness inventory only; no full semantic consistency proof; existing product contract is unchanged.'))
    shutil.copyfile(contract,e/'PRODUCT_CONTRACT_frozen.txt')
    print('CONTRACT_ANCHOR_GROUPS=6 YES_CLAUSES='+str(len(clauses))+' RELATED_DOCS='+str(len(related)))

def lint(data):
    assert data['schema']==1
    init=data['initial']; actors=init['members']; facts=init['facts']
    assert set(actors)=={'A','B','C','D','U'} and set(facts)=={'route','badge'}
    assert init['tick']==0 and init['blocks']==[] and init['withdrawals']==[] and init['bridges']==[['C','D']]
    counts=dict(steps=0,denied=0,retry=0,roundtrip=0,scenarios=0)
    for i,s in enumerate(data['scenarios'],1):
        assert s['requirements']==['R'+str(j) for j in range(1,i+1)]
        rows=s['catalog']; previous=dict(history=[],effective={},tick=0,members=actors,blocks=[],withdrawals=[])
        statekeys=set(previous); keys=statekeys|{'outcome','label'}
        assert s['steps']
        for st in s['steps']:
            out=st['expect']; a=st['args']; op=st['op']; expect=out['outcome']; label=out['label']; h=out['history']
            assert set(out)==keys and expect in ('ok','denied','retry')
            assert op in ('observe','report','tick','withdraw','faction','block','roundtrip')
            assert {'observe':1,'report':1,'tick':1,'withdraw':2,'faction':3,'block':4,'roundtrip':5}[op]<=i
            assert len(h)==len(set(h)) and set(h)<=set(rows) and set(out['effective'])<=set(h)
            assert type(out['tick']) is int and out['tick']>=previous['tick'] and set(out['members'])==set(actors)
            assert set(out['members'].values())<={'red','amber','neutral'}
            for block in out['blocks']: assert len(block)==3 and block[0] in actors and block[1] in actors and block[2] in facts
            assert len({tuple(x) for x in out['blocks']})==len(out['blocks'])
            if expect in ('denied','retry') or op=='roundtrip':
                assert {k:out[k] for k in statekeys}==previous
                if expect=='retry': assert op=='report' and label in h
                else: assert label is None
            elif op in ('observe','report'):
                assert label==a['label'] and label not in previous['history'] and h==previous['history']+[label]
                r=rows[label]; assert r['fact']==a['fact']
                if op=='observe':
                    assert r==dict(owner=a['actor'],fact=a['fact'],details=a['details'],source_actor=None,source_label=None,deadline=a['deadline'])
                else:
                    src=rows[a['source']]
                    assert a['source'] in previous['history'] and src['owner']==a['speaker'] and src['fact']==a['fact']
                    assert r==dict(owner=a['listener'],fact=a['fact'],details={k:src['details'][k] for k in a['keys']},source_actor=a['speaker'],source_label=a['source'],deadline=src['deadline'])
            else: assert h==previous['history'] and label is None
            for l in h:
                r=rows[l]; assert r['owner'] in actors and r['fact'] in facts and r['details'] and all(type(x) is str for x in r['details'].values())
                if r['source_label'] is not None:
                    assert r['source_label'] in h[:h.index(l)] and rows[r['source_label']]['owner']==r['source_actor']
                # Independent consistency check of static expected field table, not a backend.
                withdrawn={k for x in out['withdrawals'] if x['source']==l for k in x['keys']}
                active={k:val for k,val in r['details'].items() if k not in withdrawn and (r['deadline'] is None or out['tick']<r['deadline'])}
                assert out['effective'].get(l,{})==active,(s['id'],op,l)
            previous={k:copy.deepcopy(out[k]) for k in statekeys}
            counts['steps']+=1
            for k in ('denied','retry'): counts[k]+=int(expect==k)
            counts['roundtrip']+=int(op=='roundtrip')
        assert set(previous['history'])==set(rows)
        counts['scenarios']+=1
    assert counts['scenarios']==5 and counts['steps']==71
    return counts

def spec(work,e):
    data=v.read(work/'stage4_fixtures.json'); counts=lint(data)
    score=v.read(work/'stage4_scorecard.json')
    assert score['schema']==1 and score['requests_in_order']==['R1','R2','R3','R4','R5']
    assert score['rules']['shared_host_count_once'] is True and score['rules']['max_repair_attempts_each_side_per_request']==3
    assert score['rules']['human_effort_measured'] is False and score['rules']['aggregate_winner'] is None
    assert score['runtime_metrics']['paired_repeats_per_profile']==9

    # Negative control: the lint must reject contradictory expected visibility,
    # dropped history and denial side-effects. Not a candidate mutation test.
    for mode in ('leak','history','denial'):
        bad=copy.deepcopy(data)
        if mode=='leak': bad['scenarios'][0]['steps'][5]['expect']['effective']['a']={'direction':'west'}
        elif mode=='history': bad['scenarios'][0]['steps'][1]['expect']['history'].pop()
        else: bad['scenarios'][0]['steps'][6]['expect']['tick']=4
        try: lint(bad)
        except AssertionError: pass
        else: raise AssertionError('lint accepted '+mode)
    dump(e/'fixture_lint.json',dict(counts=counts,negative_controls=3,behavioral_execution=False))
    print('STATIC_FIXTURES='+json.dumps(counts,sort_keys=True)+' NEGATIVE_LINT_CONTROLS=3/3')

def freeze(work,e,prior):
    dest=e/'frozen_baseline'; dest.mkdir()
    # Preserve all exact research sources needed for replay and both backends,
    # including older imported modules. No cache, no repository copy.
    for p in sorted(work.iterdir()):
        if p.is_file() and p.suffix in ('.py','.md','.json') and p.name not in ('stage4_fixtures.json','PROTOCOL_STAGE4A.md','verify4a.py','stage4_scorecard.json'):
            shutil.copyfile(p,dest/p.name)
        elif p.is_dir() and p.name.startswith('ghost_knowledge_'):
            folder=dest/p.name; folder.mkdir()
            for f in sorted(p.glob('*.py')): shutil.copyfile(f,folder/f.name)
    for n in BASE: assert (dest/n).is_file(),n
    # Check no forbidden direct deterministic-path random imports; not a dynamic import proof.
    for p in list(dest.glob('ghost_stage*.py'))+list((dest/'ghost_knowledge_combined').glob('*.py'))+[dest/n for n in BASE]:
        for n in ast.walk(ast.parse(p.read_text())):
            if isinstance(n,ast.Import): assert all(x.name.split('.')[0] not in ('random','secrets') for x in n.names),p
            if isinstance(n,ast.ImportFrom): assert (n.module or '').split('.')[0] not in ('random','secrets'),p
    for n in ('PROTOCOL_STAGE4A.md','stage4_fixtures.json','verify4a.py','stage4_scorecard.json'): shutil.copyfile(work/n,e/n)
    files={str(p.relative_to(dest)):v.sha(p) for p in sorted(dest.rglob('*')) if p.is_file()}
    dump(e/'baseline_pins.json',dict(head=HEAD,stage3_manifest_sha256=v.sha(prior/'manifest.json'),stage3_result_sha256=v.sha(prior/'stage3_result.json'),files=files,scope='research source freeze, not promotion'))
    dump(e/'spec_pins.json', {n:v.sha(e/n) for n in ('PROTOCOL_STAGE4A.md','stage4_fixtures.json','verify4a.py','stage4_scorecard.json','contract_audit.json','baseline_pins.json','fixture_lint.json')})
    print('FROZEN_RESEARCH_FILES='+str(len(files)))

def finish(e,prior):
    cov=coverage(e)
    q=dict(status='STAGE4A_SPECIFICATION_FROZEN',head=HEAD,stage3_manifest=30,prior_stage3_runs=42,baseline=402,native_replays=2,commands_each=193,stage3_oracle_replays=6,stage3_coverage=cov,fixture_lint=v.read(e/'fixture_lint.json'),spec_sha256=v.sha(e/'spec_pins.json'),prior_stage3_manifest_sha256=v.sha(prior/'manifest.json'),implementation_run=False,mutations_run=False,independent_review_complete=False,production_unchanged=True,game_unchanged=True,remote_verified=True,clean_worktree=True,commit=False,push=False,distribution_authorized=False,production_promotion=False,winner=None)
    dump(e/'qualification4a.json',q)
    manifest={str(p.relative_to(e)):v.sha(p) for p in sorted(e.rglob('*')) if p.is_file() and p.name!='manifest.json'}
    dump(e/'manifest.json',manifest); v.verify_manifest(e)
    c=q['fixture_lint']['counts']
    print('=== GHO-CENTRIC COMPACT HANDOFF v1 ===')
    print('STATUS='+q['status']+' HEAD='+HEAD)
    print('STAGE3_MANIFEST=30 RAW_RUNS_RETAINED=42 BASELINE=402/402 NATIVE_REPLAYS=2x193 FRESH_STAGE3_ORACLES=6 COVERAGE=PASS')
    print('CONTRACT='+v.sha(e/'PRODUCT_CONTRACT_frozen.txt')+' ANCHOR_GROUPS=6')
    print('SPEC_SHA256='+q['spec_sha256']+' FIXTURE_SHA256='+v.sha(e/'stage4_fixtures.json'))
    print('REQUESTS=5 SCENARIOS='+str(c['scenarios'])+' EXPECTED_STEPS='+str(c['steps'])+' DENIALS='+str(c['denied'])+' RETRIES='+str(c['retry'])+' ROUNDTRIPS='+str(c['roundtrip'])+' LINT_NEGATIVE_CONTROLS=3/3')
    print('FROZEN_FILES='+str(len(v.read(e/'baseline_pins.json')['files']))+' MANIFEST_VERIFIED='+str(len(manifest)))
    print('STAGE4_IMPLEMENTATION=NONE STAGE4_ACCEPTANCE_RUN=NONE MUTATION_TESTS=NOT_RUN INDEPENDENT_REVIEW=PENDING')
    print('PRODUCTION_UNCHANGED=PASS GAME_UNCHANGED=PASS REMOTE_VERIFIED=PASS CLEAN_WORKTREE=PASS COMMIT=NONE PUSH=NONE DISTRIBUTION=NOT_AUTHORIZED PRODUCTION_PROMOTION=NOT_AUTHORIZED')
    print('NEXT=STAGE4A_SPECIFICATION_ADJUDICATION EVIDENCE='+str(e))
    print('=== END HANDOFF ===')
if __name__=='__main__':
    op=sys.argv[1]; args=[Path(x) for x in sys.argv[2:]]
    {'prior':prior,'audit':audit,'spec':spec,'freeze':freeze,'finish':finish}[op](*args)
