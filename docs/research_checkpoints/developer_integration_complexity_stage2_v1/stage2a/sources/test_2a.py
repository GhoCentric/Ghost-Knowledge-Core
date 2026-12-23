import unittest
import json
from pathlib import Path
from unittest.mock import patch
import study2a as r
from ghost_knowledge_preview import KnowledgeWorld as Original
from ghost_knowledge_native import KnowledgeWorld as Candidate, KnowledgeError
from indexed import Indexed
from native_adapter import Native

class Tests(unittest.TestCase):
    def test_stages(self):
        r.regression()
        for name in r.s2.CASES:
            first=r.signature(r.stage(name,'snapshot'))
            for b in r.NAMES:
                self.assertEqual(first,r.signature(r.stage(name,b)))

    def test_all_native_view_flags_and_boundary(self):
        def setup(cls):
            w=cls()
            w.fact('a',subject='s',predicate='p',value='secret')
            w.fact('b',subject='s',predicate='p',value='secret2')
            a=w.observe('x','a',details={'v':'old','other':'retain'})
            w.observe('x','b',details={'v':'unrelated'})
            ra=w.report('x','y',a)
            c=w.observe('x','a',details={'v':'new'},supersedes_fields={a:['v']})
            w.report('x','y',c,supersedes=[ra])
            return w
        a,b=setup(Original),setup(Candidate)
        self.assertEqual(a.to_bytes(),b.to_bytes())
        records=a.snapshot()['records']
        for restored in (False,True):
            if restored: b=Candidate.from_bytes(b.to_bytes())
            for actor in ('x','y','unknown'):
                for current in (False,True):
                    for status in (False,True):
                        for prov in (False,True):
                            kw=dict(current_only=current,include_status=status,include_provenance=prov)
                            full=a.view(actor,**kw).items
                            self.assertEqual(full,b.view(actor,**kw).items)
                            for fact in ('a','b','unknown'):
                                self.assertEqual(tuple(row for row in full if records[row['id']]['fact_ref']==fact),b.view(actor,fact_id=fact,**kw).items)
        for invalid in ('',0,[]):
            with self.assertRaises(KnowledgeError): b.view('x',fact_id=invalid)
        with self.assertRaises(KnowledgeError): b.view('',fact_id='a')
        with self.assertRaises(KnowledgeError): b._world.view('x',fact_id='')
        result=b.view('x',fact_id='a',current_only=True).items
        result[0]['details']['other']='modified'
        self.assertEqual(a.to_bytes(),b.to_bytes())

    def test_equivalent_and_empty_current_payload(self):
        def setup(cls):
            w=cls()
            w.fact('a',subject='s',predicate='p',value='truth')
            a=w.observe('x','a',details={'direction':'west','coat':'blue'})
            b=w.report('x','y',a)
            a2=w.observe('x','a',details={'direction':'east','coat':'gray'})
            r1=w.report('x','y',a2,supersedes_fields={b:['direction','coat']})
            r2=w.report('x','y',a2,supersedes_fields={b:['coat','direction']})
            self.assertNotEqual(r1,r2)
            return w,r1,r2
        original,one,two=setup(Original)
        native,n1,n2=setup(Candidate)
        self.assertEqual((one,two),(n1,n2))
        self.assertEqual(original.to_bytes(),native.to_bytes())
        all_rows=native.view('y',fact_id='a',include_status=True).items
        self.assertEqual(all_rows[-1]['equivalent_to'],one)
        self.assertEqual([x['id'] for x in native.view('y',current_only=True,fact_id='a').items],[one])
        self.assertEqual(all_rows[0]['current_details'],{})
        self.assertEqual(original.view('y',include_status=True).items,all_rows)

    def test_index_retry_rejection_restore(self):
        x=Indexed({'route':('a','b','c'),'other':('a','b','d')})
        a=x.observe('x',{'direction':'west','coat':'blue'})
        t=x.report('x','y',a,None)
        self.assertEqual(t,x.report('x','y',a,None))
        before=x.dump(); idx=dict(x._record_facts)
        for action in (lambda:x.report('y','z',a,None),lambda:x.observe('x',{'direction':'east'},fact='other',fields={a:['direction']}),lambda:x.restore(b'bad')):
            with self.assertRaises(x.error): action()
            self.assertEqual(before,x.dump())
            self.assertEqual(idx,x._record_facts)
        self.assertEqual(x.scoped_view('y','other'),[])
        self.assertEqual(len(x.scoped_view('y','route')),1)
        y=Indexed({})
        y.restore(before)
        self.assertEqual(y.dump(),before)
        self.assertEqual(y._record_facts,idx)
        self.assertEqual(y.scoped_view('y','route'),x.scoped_view('y','route'))
        y.scoped_view('y','route')[0]['details']['coat']='fake'
        self.assertEqual(y.dump(),before)

    def test_scope_fault_detected(self):
        for cls,name in ((Indexed,'indexed'),(Native,'native')):
            with patch.object(cls,'scoped_view',lambda self,actor,fact:self.view(actor)):
                with self.assertRaises(AssertionError): r.stage('dynamic_fact_isolation',name)

    def test_scale_small(self):
        signatures=[r.scale('distributed_8',b)['digest'] for b in r.NAMES]
        self.assertEqual(len(set(signatures)),1)
        self.assertGreater(r.attribution('distributed_8')['snapshot_ns'],0)

if __name__=='__main__': unittest.main()
