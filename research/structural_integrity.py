"""Structural preflight for finite, decoded JSON v4 snapshots; not a restore oracle."""

TOP = {'snapshot_version', 'facts', 'records', 'actor_records', 'obs_counter', 'report_counter'}
FACT = {'subject', 'predicate', 'value', 'metadata'}
RECORD = {'kind', 'actor', 'details', 'source_record', 'source_actor', 'fact_ref',
          'supersedes', 'supersedes_fields', 'equivalent_to'}


def identifier(value):
    return isinstance(value, str) and bool(value.strip())


def id_list(value):
    return isinstance(value, list) and all(identifier(item) for item in value)


def record_shape(record):
    if not isinstance(record, dict) or set(record) != RECORD:
        return False
    if record['kind'] not in ('observation', 'report'):
        return False
    if not identifier(record['actor']) or not identifier(record['fact_ref']):
        return False
    if not isinstance(record['details'], dict) or not record['details']:
        return False
    if not id_list(record['supersedes']) or not isinstance(record['supersedes_fields'], dict):
        return False
    for target, fields in record['supersedes_fields'].items():
        if not identifier(target) or not id_list(fields) or not fields:
            return False
    if record['equivalent_to'] is not None and not identifier(record['equivalent_to']):
        return False
    if record['kind'] == 'observation':
        return record['source_record'] is None and record['source_actor'] is None
    return identifier(record['source_record']) and identifier(record['source_actor'])


def shape_issues(snapshot):
    """Stable diagnostics; do not dereference record IDs or enforce chronology."""
    if not isinstance(snapshot, dict) or set(snapshot) != TOP:
        return ('envelope',)
    issues = []
    # Strict Python integer representation is specifically a prospective policy.
    if type(snapshot['snapshot_version']) is not int or snapshot['snapshot_version'] != 4:
        issues.append('version')
    for key in ('obs_counter', 'report_counter'):
        if type(snapshot[key]) is not int or snapshot[key] < 0:
            issues.append(key)
    for key in ('facts', 'records', 'actor_records'):
        if not isinstance(snapshot[key], dict):
            issues.append(key)
    if any(key in issues for key in ('facts', 'records', 'actor_records')):
        return tuple(sorted(issues))
    for fid, fact in snapshot['facts'].items():
        if (not identifier(fid) or not isinstance(fact, dict) or set(fact) != FACT
                or not identifier(fact['subject']) or not identifier(fact['predicate'])
                or not isinstance(fact['metadata'], dict)):
            issues.append('fact:' + fid)
    for rid, record in snapshot['records'].items():
        if not identifier(rid) or not record_shape(record):
            issues.append('record:' + rid)
    for actor, ids in snapshot['actor_records'].items():
        if not identifier(actor) or not id_list(ids):
            issues.append('index:' + actor)
    return tuple(sorted(issues))
