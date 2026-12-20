"""Assert independent coordinate expectations while executing covered candidates."""
import json
import sys
import types
from collections import Counter
from pathlib import Path

from research.hardening_adjudication import expected_snapshot, replace_once
from research.hardening_forensics import POLICIES, source_for
from research.structural_integrity_experiment import HASHES, canonical, digest
from research.formal_contract_stage2 import cases as historical_cases, violations, record, snapshot
from research.formal_contract_stage3 import event, expected_step, visible
from research.oracle_integrity import corrected_snapshot, schedule_allowed, coordinates, edges

TARGETS=('obs_000001','obs_000002')
NONE=('none','none')
MUTANTS=('same_event','duplicate_whole','duplicate_field','overreject_multi','wrong_return','reject_mutates')
MUTANT_HASHES={'duplicate_field': '7921d577c7efd2a8dde2a045df542df9ab841276d22eb91d21eca91e21020d91', 'duplicate_whole': 'ac5383a0806f53a9fdd56dbd9ad3e0120f54c8bbc81b6b0543724b6d6aea2dff', 'overreject_multi': '7a5b4204248eaf6f820ec1f9fd7bac2b6b315845b1c09a89e864d59145cb017a', 'reject_mutates': 'dc0d20d14b5e4abeb72c717eb3b5731e80b9cf8521e795ea0baea9b8b2120cb4', 'same_event': 'b36d939a5560045dfe1291cac507e510a3014601f005e8e5a6ae0d3abb8d2219', 'wrong_return': 'f9d94b3831cb390c50cd71bff958249aebc3f6b6df3a46f1ba84f6b6699b4f09'}


def base():
    return snapshot({TARGETS[0]:record('a',value=1), TARGETS[1]:record('a',value=2),
                     'obs_000003':record('b',value=3)})


def request(modes, number, rejected=False):
    return event('observe', ('a','f'),dict(details={'x':10+number,'y':1},**edges(modes,TARGETS)),
                 'reject' if rejected else 'append')


def forced(first,second):
    state,_=expected_step(base(),request(first,1))
    state,_=expected_step(state,request(second,2))
    return state


def load(source, name, directory):
    path=directory/(name+'.py')
    if path.exists():
        assert path.read_text()==source, name
    else:
        path.write_text(source)
    mod=types.ModuleType(name)
    sys.modules[name]=mod
    exec(compile(source,str(path.resolve()),'exec'),mod.__dict__)
    return mod


def restore_assertions(module,state,reject):
    before=canonical(state)
    labels=[]
    try:
        world=module.KnowledgeWorld.restore(state)
        status='accepted'
    except module.KnowledgeError:
        status='knowledge_error'
    except Exception as e:
        status=type(e).__name__
    if status!=('knowledge_error' if reject else 'accepted'):
        labels.append('restore_admission')
    if canonical(state)!=before:
        labels.append('restore_input_mutation')
    if status=='accepted' and not reject:
        if canonical(world.snapshot())!=before:
            labels.append('restore_roundtrip')
        for actor in ('a','b'):
            for current in (False,True):
                got=world.view(actor,include_provenance=False,current_only=current).as_dict()
                if canonical(got)!=canonical(visible(state,actor,current)):
                    labels.append('restore_view')
    return dict(status=status, failures=sorted(set(labels)))


def public_assertions(module,first,second,policy):
    expected=base()
    world=module.KnowledgeWorld.restore(expected)
    assert canonical(world.snapshot())==canonical(expected)
    prior=NONE
    rows=[]
    for number,modes in enumerate((first,second),1):
        allowed=schedule_allowed(prior,modes,policy)
        e=request(modes,number,not allowed)
        wanted,rid=expected_step(expected,e)
        before=canonical(world.snapshot())
        status='accepted'
        result=None
        try:
            result=world.observe(*e['args'],**e['kwargs'])
        except module.KnowledgeError:
            status='knowledge_error'
        except Exception as exc:
            status=type(exc).__name__
        after=world.snapshot()
        failures=[]
        if status!=('accepted' if allowed else 'knowledge_error'):
            failures.append('runtime_admission')
        if allowed and status=='accepted' and result!=rid:
            failures.append('runtime_return_id')
        if not allowed and canonical(after)!=before:
            failures.append('runtime_rejection_atomicity')
        if canonical(after)!=canonical(wanted):
            failures.append('runtime_state')
        for actor in ('a','b'):
            for current in (False,True):
                try:
                    view=world.view(actor,include_provenance=False,current_only=current).as_dict()
                except Exception:
                    failures.append('runtime_view')
                    continue
                if canonical(view)!=canonical(visible(wanted,actor,current)):
                    failures.append('runtime_view')
        rows.append(dict(event=number,expected='accepted' if allowed else 'knowledge_error',
                         status=status,expected_id=rid,actual_id=result,failures=sorted(set(failures)),
                         expected_state_sha256=digest(canonical(wanted).encode()),
                         actual_state_sha256=digest(canonical(after).encode())))
        if allowed:
            prior=modes if number==1 else prior
        expected=wanted
    return rows


def mutant_source(source,name):
    if name=='same_event':
        source=replace_once(source,'''                if old_id in record["supersedes"]:
                    raise KnowledgeError("record cannot be both fully and partially superseded")
''','')
        return replace_once(source,'if order.index(replacement_id) >= order.index(superseded_by[old_id]):',
                            'if order.index(replacement_id) > order.index(superseded_by[old_id]):')
    if name=='duplicate_whole':
        return replace_once(source,'''                if old_id == replacement_id:
                    raise KnowledgeError("record cannot supersede itself")
                if old_id in superseded_by:
                    raise KnowledgeError("record is superseded more than once")
''','''                if old_id == replacement_id:
                    raise KnowledgeError("record cannot supersede itself")
''')
    if name=='duplicate_field':
        return replace_once(source,'''                    if field not in old["details"]:
                        raise KnowledgeError("superseded field missing from target record")
                    if field in target:
                        raise KnowledgeError("record field is superseded more than once")
''','''                    if field not in old["details"]:
                        raise KnowledgeError("superseded field missing from target record")
''')
    if name=='overreject_multi':
        return replace_once(source,'        for replacement_id, record in self._records.items():\n            for old_id in record["supersedes"]:',
                            '        for replacement_id, record in self._records.items():\n            if len(record["supersedes"]) > 1:\n                raise KnowledgeError("mutant rejects multiple whole targets")\n            for old_id in record["supersedes"]:')
    if name=='wrong_return':
        return replace_once(source,'        return record_id\n\n    def _provenance_actors',
                            '        return "wrong-id"\n\n    def _provenance_actors')
    if name=='reject_mutates':
        return replace_once(source,'        supersedes_ids = self._validate_supersedes(actor, fact_id, supersedes)',
                            '        try:\n            supersedes_ids = self._validate_supersedes(actor, fact_id, supersedes)\n        except KnowledgeError:\n            self._obs_counter += 1\n            raise')
    raise ValueError(name)


def calibrate(source,directory):
    # Chosen witnesses must pass against the unmutated align control.
    specs={
        'same_event':(('both','none'),NONE,'restore','restore_admission'),
        'duplicate_whole':(('whole','none'),('whole','none'),'restore','restore_admission'),
        'duplicate_field':(('x','none'),('x','none'),'restore','restore_admission'),
        'overreject_multi':(('whole','whole'),NONE,'restore','restore_admission'),
        'wrong_return':(NONE,NONE,'runtime','runtime_return_id'),
        'reject_mutates':(('whole','none'),('whole','none'),'runtime','runtime_rejection_atomicity'),
    }
    control=load(source,'calibration_control',directory)
    result={}
    for name in MUTANTS:
        first,second,kind,required=specs[name]
        mutant=mutant_source(source,name)
        assert digest(mutant.encode())==MUTANT_HASHES[name],name
        m=load(mutant,'mutant_'+name,directory)
        def measure(mod):
            if kind=='restore':
                r=restore_assertions(mod,forced(first,second),not schedule_allowed(first,second,'align'))
                return r,r['failures']
            r=public_assertions(mod,first,second,'align')
            return r,[label for row in r for label in row['failures']]
        reference,ref_labels=measure(control)
        observed,labels=measure(m)
        assert not ref_labels,(name,reference)
        assert required in labels,(name,observed)
        result[name]=dict(kind=kind,first=first,second=second,required_detection=required,
                          control=reference,mutant=observed,sha256=digest(mutant.encode()),detected=True)
    return result


def run(path,directory):
    directory.mkdir(parents=True,exist_ok=True)
    source=Path('ghost_knowledge/core.py').read_text()
    historical=Counter()
    for name,state,labels in historical_cases():
        historical['cases']+=1
        assert violations(state)==labels,(name,violations(state),labels)
        for policy in ('restrict','align'):
            if expected_snapshot(state,labels,policy)!=corrected_snapshot(state,labels,policy):
                historical[policy+'_difference']+=1
    assert historical['cases']==5526 and not historical['restrict_difference'] and not historical['align_difference'],historical
    rows={}; representative={}; hashes={}
    raw=path.with_suffix('.jsonl')
    corpus=list(coordinates())
    assert len(corpus)==1300
    with raw.open('w') as f:
        assert len(POLICIES)==len(HASHES)==6
        for policy,expected in zip(POLICIES,HASHES):
            frozen=source_for(source,policy)
            assert digest(frozen.encode())==expected,policy
            hashes[policy]=expected
            module=load(frozen,'candidate_'+policy,directory)
            restore_policy='align' if policy in ('align','align_only') else 'restrict'
            runtime_policy='restrict' if policy in ('restrict','restrict_only') else 'align'
            counts=Counter()
            first_witness={}
            for first,second in corpus:
                state=forced(first,second)
                labels=violations(state)
                old=expected_snapshot(state,labels,restore_policy)
                new=corrected_snapshot(state,labels,restore_policy)
                coordinate=not schedule_allowed(first,second,restore_policy)
                # This is the independent oracle qualification, not an assumption
                # that candidate agreement implies correctness.
                assert new==coordinate,(policy,first,second,labels,new,coordinate)
                restore=restore_assertions(module,state,coordinate)
                runtime=public_assertions(module,first,second,runtime_policy)
                counts['cases']+=1
                counts['runtime_steps']+=len(runtime)
                counts['snapshot_expected_reject']+=int(coordinate)
                counts['snapshot_expected_accept']+=int(not coordinate)
                for step in runtime:
                    counts['runtime_expected_'+step['expected']]+=1
                tags=[]
                if old!=coordinate:
                    tags.append('historical_oracle_disagreement')
                tags.extend(restore['failures'])
                tags.extend(label for step in runtime for label in step['failures'])
                row=dict(policy=policy,first=first,second=second,stage2_labels=labels,
                         old_expected_reject=old,corrected_expected_reject=new,
                         coordinate_expected_reject=coordinate,restore=restore,runtime=runtime,tags=tags)
                counts.update(tags)
                for tag in tags:
                    first_witness.setdefault(tag,row)
                f.write(canonical(row)+'\n')
            rows[policy]=dict(sorted(counts.items()))
            representative[policy]=first_witness
            print(policy,canonical(rows[policy]))
    calibrated=calibrate(source_for(source,'align'),directory)
    print('MUTATION_CALIBRATION='+canonical({k:v['detected'] for k,v in calibrated.items()}))
    output=dict(experiment='oracle_integrity_v1',historical=dict(historical),rows=rows,
                representative=representative,calibration=calibrated,source_hashes=hashes,
                raw_sha256=digest(raw.read_bytes()),winner=None,production_authorized=False,
                limitations=['Two older observation targets, two later observation correction events, fixed actor/fact and order.',
                             'Other provenance/semantic/chronological findings remain open; report-operation interactions not newly expanded here.',
                             'Historical domain replay compares oracle decisions, not a new full historical implementation regression.',
                             'Six hand-built source mutants calibrate the selected witness assertions; not universal mutation adequacy.',
                             'Semantic coverage describes executed adjudication paths; full candidate coverage is not claimed.'])
    path.write_text(json.dumps(output,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
