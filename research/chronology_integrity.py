"""Research-only finite correction histories and necessary order constraints."""
from itertools import permutations, product
from graphlib import TopologicalSorter, CycleError

IDS = tuple(f'obs_{i:06d}' for i in range(1, 4))
MODES = ('whole', 'x', 'y')
CHOICES = ((None, None),) + tuple(product(MODES, IDS))


def snapshot(choices, order):
    records = {}
    for i, (rid, (mode, target)) in enumerate(zip(IDS, choices), 1):
        records[rid] = dict(kind='observation', actor='a', details={'x': i, 'y': 1},
                            source_record=None, source_actor=None, fact_ref='f',
                            supersedes=[target] if mode == 'whole' else [],
                            supersedes_fields={target: [mode]} if mode in ('x', 'y') else {},
                            equivalent_to=None)
    return dict(snapshot_version=4, facts={'f': dict(subject='s', predicate='p', value='truth', metadata={})},
                records=records, actor_records={'a': list(order)}, obs_counter=3, report_counter=0)


def cases():
    yield from product(product(CHOICES, repeat=3), permutations(IDS))


def legal_coordinates(choices, order, align):
    """Admission from empty history: independent of serialized graph traversal."""
    if tuple(order) != IDS:
        return False
    whole, fields = set(), set()
    for rid, (mode, target) in zip(IDS, choices):
        if mode is None:
            continue
        if target >= rid or target in whole:
            return False
        if mode == 'whole':
            if not align and any(t == target for t, _ in fields):
                return False
            whole.add(target)
        else:
            if (target, mode) in fields:
                return False
            fields.add((target, mode))
    return True


def local_backward(state):
    """Only correction ordering, not global historical validity."""
    for ids in state['actor_records'].values():
        seen = set()
        for rid in ids:
            record = state['records'][rid]
            if not (set(record['supersedes']) | set(record['supersedes_fields'])) <= seen:
                return False
            seen.add(rid)
    return True


def dependencies(state):
    """Necessary precedences: acquisition order, kind counters, explicit edges."""
    records = state['records']
    edges = set()
    for ids in state['actor_records'].values():
        edges.update(zip(ids, ids[1:]))
    for kind in ('observation', 'report'):
        ids = sorted(rid for rid, r in records.items() if r['kind'] == kind)
        edges.update(zip(ids, ids[1:]))
    for rid, r in records.items():
        refs = set(r['supersedes']) | set(r['supersedes_fields']) | {r['source_record'], r['equivalent_to']}
        edges.update((ref, rid) for ref in refs - {None})
    return edges


def order_feasible(state):
    """Acyclic necessary precedence relation; not a full event replay proof."""
    records = state['records']
    edges = dependencies(state)
    if any(a not in records or b not in records for a, b in edges):
        return False
    graph = TopologicalSorter()
    for rid in records:
        graph.add(rid)
    for a, b in sorted(edges):
        graph.add(b, a)
    try:
        tuple(graph.static_order())
    except CycleError:
        return False
    return True


def brute_feasible(state):
    edges = dependencies(state)
    for order in permutations(state['records']):
        pos = {rid: i for i, rid in enumerate(order)}
        if all(a in pos and b in pos and pos[a] < pos[b] for a, b in edges):
            return True
    return False
