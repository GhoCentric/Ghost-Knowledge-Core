"""Independent witness regression and positive controls for the isolated candidate."""
from collections import UserDict
from copy import deepcopy
import json
import sys
import unittest

def raises(exc, match=None):
    case=unittest.TestCase()
    return case.assertRaises(exc) if match is None else case.assertRaisesRegex(exc,match)
from research import cycle2_closure_candidate as m
from research import release_candidate_v5 as old

def world(mod=m):
    w=mod.KnowledgeWorld()
    w.fact('f',subject='s',predicate='p',value=1)
    return w

def append_copy(s,rid,**changes):
    row=deepcopy(s['records'][rid]); row.update(changes)
    s['report_counter']+=1
    new=f"rep_{s['report_counter']:06d}"
    s['records'][new]=row
    s['actor_records'][row['actor']].append(new)
    return new

def duplicate_fixture(mod):
    w=world(mod); a=w.observe('a','f',details={'x':1})
    r=w.report('a','b',a); s=w.snapshot()
    append_copy(s,r)
    return s

def equivalent_fixture(mod):
    w=world(mod); a=w.observe('a','f',details={'x':2})
    b=w.observe('b','f',details={'x':1})
    r=w.report('a','b',a,supersedes_fields={b:['x']})
    s=w.snapshot(); append_copy(s,r,supersedes_fields={},equivalent_to=r)
    return s

def gap_fixture(mod):
    w=world(mod); a=w.observe('a','f',details={'x':1})
    s=w.snapshot(); s['records']['obs_999999']=s['records'].pop(a)
    s['actor_records']['a']=['obs_999999']; s['obs_counter']=999999
    return s

def test_original_witnesses_reproduced():
    for make in (duplicate_fixture,equivalent_fixture,gap_fixture):
        s=make(old)
        assert old.KnowledgeWorld.restore(s).snapshot()==s
    w=old.KnowledgeWorld.restore(gap_fixture(old))
    assert w.observe('a','f',details={'x':2})=='obs_1000000'
    with raises(old.KnowledgeError,match='record id'):
        old.KnowledgeWorld.restore(w.snapshot())
    w=world(old); w.observe('a','f',details={'x':UserDict({'nested':1})})
    with raises(TypeError): json.dumps(w.snapshot(),allow_nan=False)

def test_repaired_witness_immutable():
    for version in (4,5):
        for make,message in ((duplicate_fixture,'duplicate ordinary'),(equivalent_fixture,'exact ordinary retry'),(gap_fixture,'sequence contains gaps')):
            s=make(m); s['snapshot_version']=version; before=deepcopy(s)
            with raises(m.KnowledgeError,match=message): m.KnowledgeWorld.restore(s)
            assert s==before

def test_delivery_identity_controls():
    w=world()
    a=w.observe('a','f',details={'x':[1,{'y':None,'z':True}], 'n':1.0,'s':'text'})
    c=w.observe('c','f',details={'x':[1,{'z':True,'y':None}], 'n':1,'s':'text'})
    p=w.report('a','b',a)
    assert w.report('a','b',a,details={'s':'text','n':1,'x':[1.0,{'z':True,'y':None}]})==p
    assert w.report('c','b',c)!=p
    assert w.report('a','b',a,details={'n':1})!=p
    q=w.observe('b','f',details={'n':0})
    t=w.report('a','b',a,supersedes_fields={q:['n']})
    assert t!=p
    s=w.snapshot()
    assert m.KnowledgeWorld.restore(s).snapshot()==s
    bad=deepcopy(s); payload=deepcopy(bad['records'][p]['details']); payload['n']=1
    append_copy(bad,p,details=payload)
    with raises(m.KnowledgeError,match='duplicate ordinary'): m.KnowledgeWorld.restore(bad)
    assert m.payload_key(True)!=m.payload_key(1)
    assert m.payload_key({'x':2**53+1})!=m.payload_key({'x':float(2**53+1)})
    assert m.payload_key(-0.0)==m.payload_key(0)
    # Distinct correction targets remain distinct identity classes.
    w=world(); a=w.observe('a','f',details={'x':2})
    b=w.observe('b','f',details={'x':0}); c=w.observe('b','f',details={'x':1})
    r=w.report('a','b',a,supersedes=[b]); t=w.report('a','b',a,supersedes=[c])
    assert r!=t and m.KnowledgeWorld.restore(w.snapshot()).snapshot()==w.snapshot()

def test_real_equivalent_same_source_controls():
    # Same source with proper subset, whole+field, or additional corrected
    # field absent from replacement payload: a witness still exists.
    for whole,fields in ((False,['x','y']),(True,['x']),(False,['x','z'])):
        w=world(); a=w.observe('a','f',details={'x':2,'y':2})
        b=w.observe('b','f',details={'x':1,'y':1,'z':1})
        whole_ids=[w.observe('b','f',details={'x':0})] if whole else []
        r=w.report('a','b',a,supersedes=whole_ids,supersedes_fields={b:fields})
        t=w.report('a','b',a,supersedes_fields={b:['x']})
        assert r!=t and w.snapshot()['records'][t]['equivalent_to']==r
        s=w.snapshot(); fresh=m.KnowledgeWorld.restore(s)
        assert fresh.snapshot()==s and fresh.report('a','b',a,supersedes_fields={b:['x']})==t
    # Different-source singleton retains true independent provenance.
    w=world(); a=w.observe('a','f',details={'x':2}); c=w.observe('c','f',details={'x':2})
    b=w.observe('b','f',details={'x':1}); r=w.report('a','b',a,supersedes_fields={b:['x']})
    t=w.report('c','b',c,supersedes_fields={b:['x']}); assert t!=r
    assert m.KnowledgeWorld.restore(w.snapshot()).snapshot()==w.snapshot()

def test_canonical_boundaries():
    for kind,prefix in (('observation','obs_'),('report','rep_')):
        for number in (1,999999,1000000,1000001):
            assert m.canonical_record_number(f'{prefix}{number:06d}',kind)==number
        for suffix in ('000000','0000001','١٢٣٤٥٦','12345','+00001'):
            with raises(m.KnowledgeError): m.canonical_record_number(prefix+suffix,kind)
        # Allocator boundary only: seeded private counter is NOT a valid world.
        w=world(); a=w.observe('a','f',details={'x':1})
        if kind=='observation':
            w._obs_counter=999999; rid=w.observe('a','f',details={'x':2})
        else:
            w._report_counter=999999; rid=w.report('a','b',a)
        assert rid==prefix+'1000000'
        with raises(m.KnowledgeError,match='sequence contains gaps'): m.KnowledgeWorld.restore(w.snapshot())
    previous=sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(4300)
        with raises(m.KnowledgeError,match='not canonical'):
            m.canonical_record_number('obs_'+'1'*5000,'observation')
    finally:
        sys.set_int_max_str_digits(previous)

def test_plain_json_input_domain():
    class L(list): pass
    class S(str): pass
    for data in (UserDict({'x':1}),L([1]),S('s'),{S('key'):1}):
        w=world(); before=w.snapshot()
        for call in (lambda:w.observe('a','f',details={'x':data}),
                     lambda:w.fact('g',subject='s',predicate='p',value=data),
                     lambda:w.fact('g',subject='s',predicate='p',value=0,metadata={'x':data})):
            with raises(m.KnowledgeError): call()
            assert w.snapshot()==before
        a=w.observe('a','f',details={'x':1}); before=w.snapshot()
        with raises(m.KnowledgeError): w.report('a','b',a,details={'x':data})
        assert w.snapshot()==before
        bad=deepcopy(before); bad['records'][a]['details']['x']=data
        with raises(m.KnowledgeError): m.KnowledgeWorld.restore(bad)
    # Top-level details Mapping is shallow-normalized as before; nested values plain.
    w=world(); w.observe('a','f',details=UserDict({'x':{'y':[None,True,1,1.0,'s']}}))
    s=w.snapshot(); assert m.KnowledgeWorld.restore(json.loads(json.dumps(s,allow_nan=False))).snapshot()==s

def test_copy_only_migration_scope():
    import hashlib
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from research import cycle2_preview_migration as mig
    w=world(); w.observe('a','f',details={'n':1.0}); s=w.snapshot()
    raw=mig.encode(dict(s,snapshot_version=4))
    expected=mig.encode(s)
    assert mig.screen_v4_bytes(raw)==expected
    for invalid in (b'[]',b'{"snapshot_version":4.0}',b'{"snapshot_version":3}',
                    b'{"snapshot_version":4,"snapshot_version":4}',b'{"x":NaN}',
                    b'bad',b'\xff',b'['*2000+b']'*2000):
        with raises(m.KnowledgeError): mig.screen_v4_bytes(invalid)
    with patch.object(mig,'MAX_INPUT_BYTES',1):
        with raises(m.KnowledgeError,match='byte limit'): mig.screen_v4_bytes(raw)
    with patch.object(mig.KnowledgeWorld,'restore',return_value=world()):
        with raises(m.KnowledgeError,match='changed beyond'): mig.screen_v4_bytes(raw)
    with TemporaryDirectory() as d:
        src=Path(d)/'old.json'; dst=Path(d)/'new.json'; src.write_bytes(raw)
        out=mig.copy_v4(src,dst)
        assert src.read_bytes()==raw and dst.read_bytes()==expected
        assert out==dict(input_sha256=hashlib.sha256(raw).hexdigest(),output_sha256=hashlib.sha256(expected).hexdigest(),input_bytes=len(raw),output_bytes=len(expected))
        for other in (dst,src):
            with raises(FileExistsError): mig.copy_v4(src,other)
        assert src.read_bytes()==raw and dst.read_bytes()==expected
        src.write_bytes(b'{}')
        with raises(m.KnowledgeError): mig.copy_v4(src,Path(d)/'rejected.json')
        assert not (Path(d)/'rejected.json').exists()

def test_typed_identity_key_differential():
    vals=[None,False,True,0,1,1.0,-0.0,2**53+1,float(2**53+1),'x','y',[],[1],[1.0],[True],
          {},{'a':1,'b':[False,None]},{'b':[False,None],'a':1.0},{'a':True,'b':[False,None]}]
    for a in vals:
        for b in vals:
            assert (m.payload_key(a)==m.payload_key(b))==old.value_equal(a,b)
