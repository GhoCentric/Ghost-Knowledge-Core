import unittest
from copy import deepcopy
from research.final_contract import typed_equal, projection, correction_witness


class FinalContractTests(unittest.TestCase):
    def test_typed_equality(self):
        pairs = [
            (1, 1.0, True), (0, -0.0, True), (1, 2, False), (True, 1, False),
            (False, 0.0, False), ('1', 1, False), (None, None, True),
            (True, False, False), ('a', 'b', False),
            ({}, {}, True), ({'x': 1}, {'x': 1.0}, True),
            ({'x': True}, {'x': 1}, False), ({'x': 1}, {'y': 1}, False),
            ([], [], True), ([1, {'x': 0}], [1.0, {'x': -0.0}], True),
            ([True], [1], False), ([1], [1, 2], False),
            (2**53+1, float(2**53+1), False),
        ]
        for a, b, expected in pairs:
            self.assertEqual(typed_equal(a, b), expected)
            self.assertEqual(typed_equal(b, a), expected)

    def test_projection(self):
        for a,b,expected in [
            ({}, {}, True), ({}, [], False), ({'a': {}}, {'a': {'b': 1}}, True),
            ({'a': 1}, {}, False), ({'a': True}, {'a': 1}, False),
            ({'a': 1.0}, {'a': 1, 'b': 2}, True),
            ([{'a': 1}], [{'a': 1, 'b': 2}], False),
            ([1.0], [1], True), ([1,2],[2,1],False),
        ]:
            self.assertEqual(projection(a,b),expected)

    def test_local_correction_witness(self):
        r=dict(actor='b',fact_ref='f',kind='report',details={'x':1},
               supersedes=[],supersedes_fields={},equivalent_to='t')
        t=dict(r,equivalent_to=None,supersedes_fields={'old':['x']})
        base=dict(records={'r':r,'t':t},actor_records={'b':['old','t','r']})
        self.assertTrue(correction_witness(base,'r'))
        self.assertTrue(correction_witness(base,'t'))
        for rid,key,value in [
            ('r','equivalent_to','missing'),('r','kind','observation'),
            ('r','supersedes',['old']),('r','supersedes_fields',{'old':['x']}),
            ('t','actor','c'),('t','fact_ref','g'),('t','equivalent_to','old'),
            ('t','details',{'x':True}),('t','supersedes_fields',{}),
            ('t','supersedes_fields',{'old':['y']}),
        ]:
            bad=deepcopy(base); bad['records'][rid][key]=value
            self.assertFalse(correction_witness(bad,'r'),(rid,key,value))
        for order in (['old','t'],['old','r'],['old','r','t']):
            bad=deepcopy(base); bad['actor_records']['b']=order
            self.assertFalse(correction_witness(bad,'r'))
        numerical=deepcopy(base); numerical['records']['t']['details']['x']=1.0
        self.assertTrue(correction_witness(numerical,'r'))
