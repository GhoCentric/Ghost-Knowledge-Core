"""Deterministic public-operation boundary experiment; no production mutation."""

import ast
import copy
import itertools
import json
import sys
import types
from collections import Counter
from pathlib import Path

from research.hardening_adjudication import replace_once
from research.hardening_forensics import POLICIES, source_for
from research.structural_integrity_experiment import HASHES, chain, canonical, digest
from research.runtime_boundary import reference_issues

MODES = ('direct', 'type_first', 'shared_preflight')
PATCHED_HASHES = ('6ec273280188efead8362756390c31c25484a5833601bcc757473f82c108899c', 'd8385d1961b6700edff544e7b3e7430279853b293928d56a013b602bc8eb170b', '5c6417252c7a6bc63b1ff93153a107218ece80381d77671f6ae130b68a8a31e4', 'f94082e17c6544d9748c540677274fd906307497b29435094064db76e7d1c8ea', 'a278ab9b98a8ef1b9f88487019982516e9f413a48aadab442c7a4c270dfa70c5', '5fbfbb90df96f514bcd2ee095953659e53783108080c5aba6a51bff1ae4cd87b')


def type_first(source):
    """Minimal anchored proposal: type-check before lookup or set construction."""
    source = replace_once(source, '        self._require_id(actor, "actor")\n        if fact_id not in self._facts:',
                          '        self._require_id(actor, "actor")\n        self._require_id(fact_id, "fact_id")\n        if fact_id not in self._facts:')
    source = replace_once(source, '        self._require_id(listener, "listener")\n        if source_id not in self._records:',
                          '        self._require_id(listener, "listener")\n        self._require_id(source_id, "source_id")\n        if source_id not in self._records:')
    source = replace_once(source, '        """Host-only truth query. Never pass this object to an NPC as its view."""\n        if fact_id not in self._facts:',
                          '        """Host-only truth query. Never pass this object to an NPC as its view."""\n        self._require_id(fact_id, "fact_id")\n        if fact_id not in self._facts:')
    source = replace_once(source, '''        if len(supersedes) != len(set(supersedes)):
            raise KnowledgeError("supersedes contains duplicate record id")
        result: list[str] = []
        for record_id in supersedes:
            self._require_id(record_id, "supersedes record id")
            result.append(record_id)
        return result''', '''        result: list[str] = []
        for record_id in supersedes:
            self._require_id(record_id, "supersedes record id")
            result.append(record_id)
        if len(result) != len(set(result)):
            raise KnowledgeError("supersedes contains duplicate record id")
        return result''')
    return replace_once(source, '''            if len(fields) != len(set(fields)):
                raise KnowledgeError("supersedes_fields contains duplicate field")
            clean: list[str] = []
            for field in fields:
                self._require_id(field, "superseded field")
                clean.append(field)
            result[record_id] = clean''', '''            clean: list[str] = []
            for field in fields:
                self._require_id(field, "superseded field")
                clean.append(field)
            if len(clean) != len(set(clean)):
                raise KnowledgeError("supersedes_fields contains duplicate field")
            result[record_id] = clean''')


def load_module(source, name):
    module = types.ModuleType(name)
    sys.modules[name] = module
    exec(compile(source, name, 'exec'), module.__dict__)
    return module


def metrics(source):
    tree = ast.parse(source)
    return dict(ast_statements=sum(isinstance(n, ast.stmt) for n in ast.walk(tree)),
                lines=len(source.splitlines()), sha256=digest(source.encode()))


BASE = {
    'fact': dict(fact_id='new', subject='s', predicate='p', value={'x': [True, 1]}),
    'observe': dict(actor='a', fact_id='f', details={'x': 2}),
    'report': dict(speaker='a', listener='d', source_id='obs_000001'),
    'truth': dict(fact_id='f'),
    'view': dict(actor='b'),
}


def cases():
    # Exact previous ten runtime calls, with the same chain fixture.
    prior = [
        ('observe_fact_list', 'observe', {'fact_id': []}, 'reference'),
        ('observe_fact_object', 'observe', {'fact_id': {}}, 'reference'),
        ('report_source_list', 'report', {'source_id': []}, 'reference'),
        ('report_source_object', 'report', {'source_id': {}}, 'reference'),
        ('observe_whole_nested', 'observe', {'supersedes': [[]]}, 'reference'),
        ('observe_field_nested', 'observe', {'supersedes_fields': {'obs_000001': [{}]}}, 'reference'),
        ('report_whole_nested', 'report', {'supersedes': [[]]}, 'reference'),
        ('report_field_nested', 'report', {'supersedes_fields': {'rep_000001': [{}]}}, 'reference'),
        ('observe_whole_string', 'observe', {'supersedes': 'x'}, 'reference'),
        ('report_field_string', 'report', {'supersedes_fields': {'rep_000001': 'x'}}, 'reference'),
    ]
    for name, op, overrides, family in prior:
        yield name, 'prior', op, dict(BASE[op], **overrides)
    invalid_ids = [None, False, 7, 1.25, '', ' ', [], {}, ['x'], {'x': 1}]
    for op, key in [('observe','fact_id'), ('report','source_id'), ('truth','fact_id')]:
        for i, v in enumerate(invalid_ids):
            yield f'{op}.{key}.{i}', 'reference', op, dict(BASE[op], **{key:v})
    for op in ('observe', 'report'):
        rid = 'obs_000001' if op=='observe' else 'rep_000001'
        for i,v in enumerate((False, 1, 'x', {}, [None], [False], [1], [''], [' '], [[]], [{}], [rid, []])):
            yield f'{op}.whole.{i}', 'reference', op, dict(BASE[op], supersedes=v)
        for i,v in enumerate((False, 1, 'x', [], {'': ['x']}, {' ': ['x']},
                              {rid:None}, {rid:False}, {rid:'x'}, {rid:{}}, {rid:[]},
                              {rid:[None]}, {rid:[False]}, {rid:[1]}, {rid:['']},
                              {rid:[' ']}, {rid:[[]]}, {rid:[{}]}, {rid:['x', {}]})):
            yield f'{op}.fields.{i}', 'reference', op, dict(BASE[op], supersedes_fields=v)
        # Mixed malformed references and context; may stop at an earlier legitimate error.
        key = 'fact_id' if op=='observe' else 'source_id'
        correct = BASE[op][key]
        for i,(ref,whole,fields) in enumerate(itertools.product(
                (correct, 'absent', []), (None, [[]]), (None, {rid:[{}]}))):
            if ref != [] and whole is None and fields is None:
                continue
            yield f'{op}.mixed.{i}', 'reference', op, dict(BASE[op], **{key:ref,'supersedes':whole,'supersedes_fields':fields})
    for op, key in (('fact','fact_id'), ('fact','subject'), ('fact','predicate'),
                    ('observe','actor'), ('report','speaker'), ('report','listener'), ('view','actor')):
        for i,v in enumerate(invalid_ids):
            yield f'{op}.{key}.{i}', 'other_invalid', op, dict(BASE[op], **{key:v})
    for op, key, values in (
        ('fact','metadata', ([], 'x', 7)),
        ('observe','details', (None, {}, [], 'x', 7)),
        ('report','details', ({}, [], 'x', 7)),
    ):
        for i,v in enumerate(values):
            yield f'{op}.{key}.{i}', 'other_invalid', op, dict(BASE[op], **{key:v})
    for name,op,overrides in (
        ('duplicate_fact','fact',{'fact_id':'f'}),
        ('unknown_fact','observe',{'fact_id':'absent'}),
        ('unknown_truth','truth',{'fact_id':'absent'}),
        ('unknown_source','report',{'source_id':'absent'}),
        ('wrong_owner','report',{'speaker':'b'}),
        ('provenance_cycle','report',{'listener':'a'}),
        ('payload_invention','report',{'details':{'invented':1}}),
        ('whole_duplicate','observe',{'supersedes':['obs_000001','obs_000001']}),
        ('field_duplicate','observe',{'supersedes_fields':{'obs_000001':['x','x']}}),
        ('whole_unknown','observe',{'supersedes':['absent']}),
        ('field_unknown','observe',{'supersedes_fields':{'absent':['x']}}),
        ('whole_wrong_owner','observe',{'supersedes':['rep_000001']}),
        ('field_wrong_owner','observe',{'supersedes_fields':{'rep_000001':['x']}}),
        ('field_unknown_name','observe',{'supersedes_fields':{'obs_000001':['absent']}}),
        ('overlap','observe',{'supersedes':['obs_000001'],'supersedes_fields':{'obs_000001':['x']}}),
    ):
        yield name,'relational',op,dict(BASE[op],**overrides)
    for op in BASE:
        yield f'{op}.valid_default','valid',op,dict(BASE[op])
    for name,op,overrides in (
        ('fact_metadata','fact',{'metadata':{'nested':{'x':[None,True,1]}}}),
        ('fact_null','fact',{'value':None,'metadata':None}),
        ('observe_nested','observe',{'details':{'x':{'y':[True,1]}}}),
        ('observe_whole','observe',{'supersedes':['obs_000001']}),
        ('observe_fields','observe',{'supersedes_fields':{'obs_000001':['x']}}),
        ('observe_empty_options','observe',{'supersedes':[],'supersedes_fields':{}}),
        ('report_retry','report',{'listener':'b'}),
        ('report_projection','report',{'details':{'x':1}}),
        ('report_whole','report',{'listener':'b','supersedes':['rep_000001']}),
        ('report_fields','report',{'listener':'b','supersedes_fields':{'rep_000001':['x']}}),
        ('report_relay','report',{'speaker':'b','source_id':'rep_000001'}),
        ('report_empty_options','report',{'supersedes':[],'supersedes_fields':{}}),
        ('view_unknown','view',{'actor':'unused'}),
    ):
        yield name,'valid',op,dict(BASE[op],**overrides)
    for include_provenance,current_only,include_status in itertools.product((False,True),repeat=3):
        yield f'view.{int(include_provenance)}{int(current_only)}{int(include_status)}','valid','view',dict(
            BASE['view'],include_provenance=include_provenance,current_only=current_only,include_status=include_status)
    # Truthiness of view flags is not adjudicated here.
    for key in ('include_provenance','current_only','include_status'):
        for i,value in enumerate((None, 0, 1, [], 'yes')):
            yield f'view.{key}.{i}','policy','view',dict(BASE['view'],**{key:value})


def call(module, world, mode, op, args):
    if mode == 'shared_preflight':
        issues = reference_issues(op, args)
        if issues:
            raise module.KnowledgeError('reference preflight: '+','.join(issues))
    value = getattr(world, op)(**args)
    return value.as_dict() if op=='view' else value


def outcome(module, world, mode, op, args):
    try:
        return dict(status='accepted',value=call(module,world,mode,op,args))
    except module.KnowledgeError as error:
        return dict(status='knowledge_error',error=str(error))
    except Exception as error:
        # Measurement only. No exception translation in either proposal.
        return dict(status='unexpected_exception',exception=type(error).__name__,error=str(error))


def state(world):
    snapshot=world.snapshot()
    return dict(snapshot_sha256=digest(canonical(snapshot).encode()),
                counters=[snapshot['obs_counter'],snapshot['report_counter']],
                views={actor:world.view(actor,include_status=True).as_dict() for actor in ('a','b','c','d','post_a','post_b')})


def continuation(module, world, mode):
    ids=[]
    calls=[('fact',dict(fact_id='post',subject='s',predicate='p',value={'x':1})),
           ('observe',dict(actor='post_a',fact_id='post',details={'x':1}))]
    for op,args in calls:
        ids.append(call(module,world,mode,op,args))
    report=dict(speaker='post_a',listener='post_b',source_id=ids[-1])
    ids.append(call(module, world, mode, 'report', report))
    ids.append(call(module, world, mode, 'report', report))
    snapshot=world.snapshot()
    restored=module.KnowledgeWorld.restore(snapshot)
    exact=canonical(restored.snapshot())==canonical(snapshot)
    later=dict(actor='post_b',fact_id='post',details={'x':2})
    a=call(module,world,mode,'observe',later)
    b=call(module,restored,mode,'observe',later)
    return dict(ids=ids, retry_exact=ids[-1]==ids[-2], restore_exact=exact,
                restart_continuation_exact=a==b and canonical(world.snapshot())==canonical(restored.snapshot()),
                next_id=a, end=state(world))


def evaluate(module, mode, op, args):
    world,*_=chain(module)
    before=state(world)
    request=copy.deepcopy(args)
    original=canonical(request)
    result=outcome(module,world,mode,op,request)
    after=state(world)
    return dict(result=result,before=before,after=after,unchanged=before==after,
                arguments_unchanged=canonical(request)==original,
                continuation=continuation(module,world,mode))


def run(path):
    source=Path('ghost_knowledge/core.py').read_text()
    raw=path.with_suffix('.jsonl')
    totals={}; witnesses={}; costs={}
    corpus=list(cases())
    assert len({name for name,*_ in corpus})==len(corpus)
    with raw.open('w') as stream:
        assert len(POLICIES)==len(HASHES)==len(PATCHED_HASHES)==6
        for policy,expected,patched_expected in zip(POLICIES,HASHES,PATCHED_HASHES):
            frozen=source_for(source,policy)
            assert digest(frozen.encode())==expected,policy
            patched=type_first(frozen)
            assert digest(patched.encode())==patched_expected,policy
            modules={'direct':load_module(frozen,'runtime_direct_'+policy),
                     'type_first':load_module(patched,'runtime_type_first_'+policy)}
            modules['shared_preflight']=modules['direct']
            costs[policy]={'direct':metrics(frozen),'type_first':metrics(patched),
                           'shared_preflight_core':metrics(frozen)}
            controls={}
            for mode,module in modules.items():
                world,*_=chain(module)
                controls[mode]=continuation(module,world,mode)
            counts=Counter()
            first={}
            for name,family,op,args in corpus:
                issues=reference_issues(op,args)
                results={mode:evaluate(modules[mode],mode,op,args) for mode in MODES}
                labels=[]
                if bool(issues)!=(family in ('reference','prior')):
                    labels.append('reference_classification_disagreement')
                direct=results['direct']
                for mode,data in results.items():
                    status=data['result']['status']
                    labels.append(mode+'_'+status)
                    labels.append(family+'_'+mode+'_'+status)
                    if not data['arguments_unchanged']:
                        labels.append(mode+'_arguments_mutated')
                    if not (data['continuation']['retry_exact'] and data['continuation']['restore_exact']
                            and data['continuation']['restart_continuation_exact']):
                        labels.append(mode+'_continuation_integrity_failure')
                    if family in ('reference','prior','other_invalid','relational'):
                        if status=='accepted':
                            labels.append(mode+'_invalid_accepted')
                        if not data['unchanged']:
                            labels.append(mode+'_invalid_state_changed')
                        if data['continuation']!=controls[mode]:
                            labels.append(mode+'_invalid_continuation_difference')
                    if family=='valid' and status!='accepted':
                        labels.append(mode+'_valid_rejected')
                    if mode!='direct' and family in ('valid','relational','other_invalid','policy') and data!=direct:
                        labels.append(mode+'_unaffected_control_difference')
                    if mode!='direct' and family in ('reference','prior') and status!='knowledge_error':
                        labels.append(mode+'_reference_not_controlled')
                row=dict(policy=policy,name=name,family=family,operation=op,arguments=args,
                         reference_issues=issues,results=results,labels=labels)
                stream.write(canonical(row)+'\n')
                counts[family]+=1; counts.update(labels)
                for label in labels:
                    if 'unexpected_exception' in label or 'difference' in label or 'failure' in label or name.startswith('observe_fact_list'):
                        first.setdefault(label,{'name':name,'operation':op,'arguments':args,
                                                'results':{mode:r['result'] for mode,r in results.items()}})
            totals[policy]=dict(sorted(counts.items()))
            witnesses[policy]=first
            print(policy,canonical({key:counts[key] for key in (
                'prior','reference','other_invalid','relational','valid','policy',
                'direct_unexpected_exception','type_first_unexpected_exception','shared_preflight_unexpected_exception',
                'prior_direct_unexpected_exception','direct_invalid_state_changed',
                'type_first_unaffected_control_difference','shared_preflight_unaffected_control_difference')}))
    result=dict(experiment='runtime_boundary_integrity_v1',rows=totals,witnesses=witnesses,
                source_metrics=costs,shared_predicate_metrics=metrics(Path('research/runtime_boundary.py').read_text()),
                raw_sha256=digest(raw.read_bytes()),winner=None,production_authorized=False,
                limitations=['Finite decoded JSON argument corpus; no custom hostile objects, raw JSON parser or arbitrary recursion.',
                             'Shared preflight only validates dangerous reference shapes; other validation remains delegated.',
                             'Type-first moves duplicate checking after type validation; error precedence for malformed calls may differ.',
                             'View flag truthiness is recorded as an unresolved policy; not treated as invalid.',
                             'Per-policy comparison does not resolve prior correction or semantic policy disagreements.',
                             'Source metrics do not include wrapper dispatch overhead; no timing or production cost claim.'])
    path.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    run(Path(sys.argv[1]))
