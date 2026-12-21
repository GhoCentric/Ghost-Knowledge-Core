from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from research.targeted_repair import value_equal, candidate_module, candidate_source, require_equivalent_witness
from research.final_contract import typed_equal


class TargetedRepairTests(unittest.TestCase):
    def test_values(self):
        pairs = [
            ({}, {}, True), ({'x': 1}, {'x': 1.0}, True), ({'x':1},{'x':True},False),
            ({'x':1},{'y':1},False), ({}, [], False), ([], [], True),
            ([1], [1.0],True), ([1],[True],False), ([1],[1,2],False), ([],{},False),
            (True,True,True),(True,1,False),(1,True,False),(False,0,False),
            (1,1.0,True),(1,2,False),(0,-0.0,True),(2**53+1,float(2**53+1),False),
            (None,None,True),(None,0,False),('x','x',True),('x','y',False),('1',1,False),
        ]
        for a,b,expected in pairs:
            for x,y in ((a,b),(b,a)):
                self.assertEqual(value_equal(x,y), expected)
                self.assertEqual(value_equal(x,y), typed_equal(x,y))

    def test_pinning(self):
        base=Path('ghost_knowledge/core.py').read_text()
        with self.assertRaisesRegex(ValueError,'production source'):
            candidate_source(base+'\n')
        with patch('research.targeted_repair.type_first',return_value='wrong'):
            with self.assertRaisesRegex(ValueError,'restrict/type-first'):
                candidate_source(base)
        self.assertIn('value_equal',candidate_source(base))

    def test_witness(self):
        target=dict(equivalent_to=None,supersedes=[],supersedes_fields={'old':['x']},details={'x':1})
        eq=dict(target,equivalent_to='target',supersedes_fields={})
        snapshot={'records':{'target':target,'eq':eq}}
        require_equivalent_witness(snapshot,ValueError)
        for key,value in [('supersedes',['old']),('supersedes_fields',{'old':['x']})]:
            invalid=deepcopy(snapshot); invalid['records']['eq'][key]=value
            with self.assertRaisesRegex(ValueError,'correction edges'):
                require_equivalent_witness(invalid,ValueError)
        for fields in ({},{'old':['y']}):
            invalid=deepcopy(snapshot); invalid['records']['target']['supersedes_fields']=fields
            with self.assertRaisesRegex(ValueError,'no field correction'):
                require_equivalent_witness(invalid,ValueError)

    def test_runtime_restore_delivery(self):
        base=Path('ghost_knowledge/core.py').read_text()
        with TemporaryDirectory() as d:
            m=candidate_module(base,Path(d)/'candidate.py')
            w=m.KnowledgeWorld()
            w.fact('f',subject='s',predicate='p',value=1)
            a=w.observe('a','f',details={'x':1,'y':2})
            c=w.observe('c','f',details={'x':1.0,'y':2})
            old=w.observe('b','f',details={'x':0,'y':2})
            target=w.report('a','b',a,supersedes_fields={old:['x']})
            equivalent=w.report('c','b',c,supersedes_fields={old:['x']})
            plain=w.report('c','b',c)
            self.assertNotEqual(equivalent,plain)
            self.assertEqual(w.snapshot()['records'][equivalent]['equivalent_to'],target)
            self.assertIsNone(w.snapshot()['records'][plain]['equivalent_to'])
            before=w.snapshot()
            restored=m.KnowledgeWorld.restore(before)
            self.assertEqual(restored.report('c','b',c),plain)
            self.assertEqual(restored.report('c','b',c,supersedes_fields={old:['x']}),equivalent)
            self.assertEqual(restored.snapshot(),before)
            with self.assertRaises(m.KnowledgeError):
                restored.report('a','b',a,details={'x':True})
            self.assertEqual(restored.snapshot(),before)
            fake=deepcopy(before)
            fake['records'][plain]['equivalent_to']=equivalent
            with self.assertRaises(m.KnowledgeError):
                m.KnowledgeWorld.restore(fake)
