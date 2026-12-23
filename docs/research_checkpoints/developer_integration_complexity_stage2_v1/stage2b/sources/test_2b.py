import copy
import itertools
from collections import UserDict
import unittest
from unittest.mock import patch
from ghost_knowledge_native import api as original
from ghost_knowledge_boundary import api as boundary
from ghost_knowledge_combined import api as combined
from ghost_knowledge_copy import api as copying
from ghost_knowledge_native import _core as oldcore
from ghost_knowledge_combined import _core as newcore
import test_2a
import study2b as b

def outcome(fn,*args,**kw):
    try: return ('ok',fn(*args,**kw))
    except ValueError as e: return ('error',str(e))

class Tests(unittest.TestCase):
    def test_exact_boundaries(self):
        strings=['','a',' ', 'a'*126,'a'*127,'a'*128,'a'*1022,'a'*1023,
                 '"','\\','\n','\x00','\x7f','é','😀','\ud800','\uffff']
        strings += [chr(i) for i in range(256)]
        strings += [chr(i) for i in (0x100,0x7ff,0x800,0xd7ff,0xdfff,0xe000,0x10000,0x10ffff)]
        for s in strings:
            self.assertEqual(original._string_bytes(s),boundary._string_bytes(s))
            self.assertEqual(outcome(original._identifier,s),outcome(boundary._identifier,s))
        for s in (None,0,True,[],{}): self.assertEqual(outcome(original._identifier,s),outcome(boundary._identifier,s))
        for k,v in itertools.product(strings[:17],strings[:17]):
            for limit in (0,2,6,128,1024):
                value={k:v,'z':'😀'}
                self.assertEqual(outcome(original._bounded,value,limit),outcome(boundary._bounded,value,limit),(k,v,limit))
        payloads=[{}, {'a':1},{'a':False},{'a':None},{'a':[1,{'b':'c'}]}, {'a':float('inf')},
                  {1:'x'},{str(i):'' for i in range(255)},{str(i):'' for i in range(256)},{str(i):'' for i in range(511)},{str(i):'' for i in range(512)},['x']*512]
        for v in payloads:
            for lim in (2,128,1024,10000):
                self.assertEqual(outcome(original._bounded,v,lim),outcome(boundary._bounded,v,lim))
        for n in (0,1,2,4,8,64,254,255,256):
            for pattern in ('ascii','escape','unicode'):
                v={str(i)+'"': ('a' if pattern=='ascii' else '\\n' if pattern=='escape' else '😀')* (i%4) for i in range(n)}
                size=len(original._encode(v))
                for limit in (max(0,size-1),size,size+1,1024):
                    self.assertEqual(outcome(original._bounded,v,limit),outcome(boundary._bounded,v,limit))
        for w,f in itertools.product((None,[],['a'],False,{'x':1}), (None,{}, {'a':['x']},[],{'a':'x'})):
            self.assertEqual(outcome(original._corrections,w,f),outcome(boundary._corrections,w,f))

    def test_copy_map_and_nested_detachment(self):
        for v in (None,{}, {'a':'x'},{'a':1},{'a':[1,{'b':'c'}]}, {'a':float('nan')}, {1:'x'}, UserDict({'a':'b'}), [1], 'x'):
            self.assertEqual(outcome(oldcore._copy_map,v),outcome(newcore._copy_map,v))
        for api in (original,boundary,copying,combined):
            w=api.KnowledgeWorld()
            w.fact('f',subject='s',predicate='p',value={'truth':['private']},metadata={'tags':['m']})
            details={'nested':{'x':[1,False]},'flat':'blue'}
            r=w.observe('a','f',details=details)
            details['nested']['x'].append('bad')
            d=w.report('a','b',r)
            before=w.to_bytes()
            for cur,stat,prov in itertools.product((False,True),repeat=3):
                row=w.view('b',current_only=cur,include_status=stat,include_provenance=prov,fact_id='f').items[0]
                row['details']['nested']['x'].append('bad')
                if stat: row['current_details']['nested']['x'].append('bad')
                self.assertEqual(w.to_bytes(),before)
            restored=api.KnowledgeWorld.from_bytes(before)
            self.assertEqual(restored.to_bytes(),before)
            self.assertEqual(restored.view('b').items,w.view('b').items)

    def test_native_flags_and_equivalence_all_candidates(self):
        for api in (boundary,copying,combined):
            with patch.object(test_2a,'Candidate',api.KnowledgeWorld),patch.object(test_2a,'KnowledgeError',api.KnowledgeError):
                test_2a.Tests().test_all_native_view_flags_and_boundary()
                test_2a.Tests().test_equivalent_and_empty_current_payload()

    def test_report_rejections_retry_and_equivalence(self):
        for api in (original,boundary,copying,combined):
            w=api.KnowledgeWorld();w.fact('f',subject='s',predicate='p',value='v')
            a=w.observe('a','f',details={'x':'old','y':'z'})
            d=w.report('a','b',a)
            self.assertEqual(w.report('a','b',a),d)
            for args,kw in [(('a','b','missing'),{}),(('b','c',a),{}),(('a','b',a),{'details':{}}),(('a','b',a),{'details':{'x':'invented'}}),(('b','a',d),{})]:
                before=w.to_bytes()
                with self.assertRaises(api.KnowledgeError): w.report(*args,**kw)
                self.assertEqual(w.to_bytes(),before)
            c=w.observe('a','f',details={'x':'new','y':'w'})
            x=w.report('a','b',c,supersedes_fields={d:['x','y']})
            y=w.report('a','b',c,supersedes_fields={d:['y','x']})
            self.assertNotEqual(x,y)
            self.assertEqual(w.report('a','b',c,supersedes_fields={d:['y','x']}),y)
            self.assertEqual(w.to_bytes(),api.KnowledgeWorld.from_bytes(w.to_bytes()).to_bytes())

    def test_stage_and_scale_oracles(self):
        b.regress()
        for n in b.a.s2.CASES:
            baseline=b.a.signature(b.a.stage(n,'native'))
            for label in b.NAMES:
                self.assertEqual(b.a.signature(b.a.stage(n,label)),baseline)
        self.assertEqual(len({b.a.scale('distributed_8',label)['digest'] for label in b.NAMES}),1)

if __name__=='__main__':unittest.main()
