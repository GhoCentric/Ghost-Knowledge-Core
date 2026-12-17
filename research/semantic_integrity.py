"""Research predicates only, for well-shaped JSON snapshots."""
import json


def identity(value):
    """Strict serialized value identity; numeric spelling policy is provisional."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def subset(candidate, source):
    """Object projection; arrays remain atomic, with typed JSON equality."""
    if isinstance(candidate, dict):
        return isinstance(source, dict) and all(k in source and subset(v, source[k]) for k, v in candidate.items())
    return identity(candidate) == identity(source)


def equivalence_witness(snapshot, rid):
    """Necessary local witness, not a proof of complete runtime reachability."""
    records = snapshot['records']
    record = records[rid]
    target_id = record['equivalent_to']
    if target_id is None:
        return True
    target = records.get(target_id)
    if target is None or record['kind'] != 'report' or record['supersedes'] or record['supersedes_fields']:
        return False
    if target['actor'] != record['actor'] or target['fact_ref'] != record['fact_ref'] or target['equivalent_to'] is not None:
        return False
    if identity(target['details']) != identity(record['details']):
        return False
    order = snapshot['actor_records'][record['actor']]
    if target_id not in order or rid not in order or order.index(target_id) >= order.index(rid):
        return False
    return any(field in record['details'] for fields in target['supersedes_fields'].values() for field in fields)
