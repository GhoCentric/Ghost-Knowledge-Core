"""Necessary precedence relations for well-shaped finite snapshots."""
from itertools import permutations
from graphlib import TopologicalSorter, CycleError
KINDS=('actor','counter','provenance','correction','equivalence')

def edges(s):
    e={k:set() for k in KINDS}; r=s['records']
    for ids in s['actor_records'].values(): e['actor'].update(zip(ids,ids[1:]))
    for kind in ('observation','report'):
        ids=sorted((i for i,v in r.items() if v['kind']==kind),key=lambda i:int(i.split('_')[-1])); e['counter'].update(zip(ids,ids[1:]))
    for i,v in r.items():
        for k,refs in [('provenance',[v['source_record']]),('equivalence',[v['equivalent_to']]),('correction',v['supersedes']+list(v['supersedes_fields']))]:
            e[k].update((j,i) for j in refs if j is not None)
    return e

def feasible(nodes,e):
    g=TopologicalSorter(); [g.add(n) for n in nodes]
    for a,b in sorted(e):
        if a not in nodes or b not in nodes: return False
        g.add(b,a)
    try: tuple(g.static_order()); return True
    except CycleError: return False

def orders(nodes,e):
    for seq in permutations(nodes):
        p={n:i for i,n in enumerate(seq)}
        if all(a in p and b in p and p[a]<p[b] for a,b in e): yield seq
