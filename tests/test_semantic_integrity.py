from copy import deepcopy
from research.semantic_integrity import identity, subset, equivalence_witness


def test_identity_and_projection():
    assert identity({'b': 1, 'a': True}) == identity({'a': True, 'b': 1})
    assert not subset({'x': True}, {'x': 1})
    assert not subset({'x': [True]}, {'x': [1]})
    assert subset({'x': {'a': 1}}, {'x': {'a': 1, 'b': 2}})
    assert not subset({'x': {}}, {'x': 1})
    assert not subset({'missing': 1}, {})
    assert subset({}, {})


def test_equivalence_witness():
    t = dict(kind='observation', actor='b', fact_ref='f', equivalent_to=None, details={'x': 2}, supersedes=[], supersedes_fields={'old': ['x']})
    r = dict(t, kind='report', equivalent_to='t', supersedes_fields={})
    s = dict(records={'t': t, 'r': r}, actor_records={'b': ['t', 'r']})
    assert equivalence_witness(s, 't') and equivalence_witness(s, 'r')
    for key, value in [('equivalent_to','missing'), ('kind','observation'), ('supersedes',['old']), ('supersedes_fields',{'old':['x']}), ('actor','a'), ('fact_ref','g'), ('details',{'x':3})]:
        q=deepcopy(s); q['records']['r'][key]=value; q['actor_records']['a']=['r']; assert not equivalence_witness(q,'r')
    q=deepcopy(s); q['records']['t']['equivalent_to']='old'; assert not equivalence_witness(q,'r')
    for order in (['r'], ['t'], ['r','t']):
        q=deepcopy(s); q['actor_records']['b']=order; assert not equivalence_witness(q,'r')
    for fields in ({}, {'old':['z']}):
        q=deepcopy(s); q['records']['t']['supersedes_fields']=fields; assert not equivalence_witness(q,'r')
