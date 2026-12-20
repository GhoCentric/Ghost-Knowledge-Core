"""Prospective semantic predicates for validated, finite decoded JSON values.

This is a specification, not a production repair. Python ints/floats are
compared numerically without coercing integers to floats; C# range/precision
and raw JSON lexical representation require separate implementation decisions.
"""


def typed_equal(left, right):
    if type(left) in (int, float) and type(right) in (int, float):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(typed_equal(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(typed_equal(a, b) for a, b in zip(left, right))
    return left == right


def projection(request, source):
    """Object projections are recursive; arrays are atomic ordered values."""
    if isinstance(request, dict):
        return isinstance(source, dict) and all(k in source and projection(v, source[k]) for k, v in request.items())
    return typed_equal(request, source)


def correction_witness(snapshot, rid):
    """Necessary local witness, not a reconstruction of the original request."""
    records = snapshot['records']
    r = records[rid]
    target_id = r['equivalent_to']
    if target_id is None:
        return True
    target = records.get(target_id)
    if target is None or r['kind'] != 'report' or r['supersedes'] or r['supersedes_fields']:
        return False
    if target['actor'] != r['actor'] or target['fact_ref'] != r['fact_ref'] or target['equivalent_to'] is not None:
        return False
    if not typed_equal(r['details'], target['details']):
        return False
    order = snapshot['actor_records'][r['actor']]
    if rid not in order or target_id not in order or order.index(target_id) >= order.index(rid):
        return False
    return any(field in r['details'] for fields in target['supersedes_fields'].values() for field in fields)
