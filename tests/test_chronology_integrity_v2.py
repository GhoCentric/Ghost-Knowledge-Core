from research.chronology_integrity_v2 import KINDS, edges, feasible, orders

def test_edge_classes():
    s={'actor_records':{'a':['obs_000002','obs_000010'],'b':['rep_000001','rep_000002']},'records':{}}
    for rid in ('obs_000002','obs_000010','rep_000001','rep_000002'):
        s['records'][rid]=dict(kind='observation' if rid.startswith('obs') else 'report',source_record=None,equivalent_to=None,supersedes=[],supersedes_fields={})
    a,b,c,d=s['records']
    s['records'][c]['source_record']=a
    s['records'][d].update(source_record=b,equivalent_to=c,supersedes=[c],supersedes_fields={c:['x']})
    e=edges(s)
    assert tuple(e)==KINDS
    assert e=={'actor':{(a,b),(c,d)},'counter':{(a,b),(c,d)},'provenance':{(a,c),(b,d)},'correction':{(c,d)},'equivalence':{(c,d)}}
    for mask in range(32):
        selected=set().union(*(e[k] for i,k in enumerate(KINDS) if mask & (1<<i)))
        assert feasible(s['records'],selected)==bool(list(orders(s['records'],selected)))

def test_impossible_and_missing_dependencies():
    nodes=('a','b')
    for relation,expected in [(set(),True),({('a','b')},True),({('a','b'),('b','a')},False),({('a','a')},False),({('missing','b')},False),({('a','missing')},False)]:
        assert feasible(nodes,relation)==expected
        assert bool(list(orders(nodes,relation)))==expected
    assert feasible((),set())
    assert list(orders((),set()))==[()]
