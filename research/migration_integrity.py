"""Independent observations of migration loss; not historical schema authority."""
from copy import deepcopy


def legacy_projection(snapshot):
    """Expected current migration behavior for *synthetic* v1-v3 envelopes."""
    version = snapshot['snapshot_version']
    if version not in (1, 2, 3):
        raise ValueError('legacy projection requires v1-v3')
    result = deepcopy(snapshot)
    result['snapshot_version'] = 4
    for record in result['records'].values():
        if version == 1:
            record['supersedes'] = []
        record['supersedes_fields'] = {}
        record['equivalent_to'] = None
    return result


def erased_relations(before, after):
    """Report nonempty supplied correction/equivalence relations no longer present."""
    losses = []
    for rid, record in before['records'].items():
        target = after['records'].get(rid, {})
        for field in ('supersedes', 'supersedes_fields', 'equivalent_to'):
            value = record.get(field)
            if value and target.get(field) != value:
                losses.append((rid, field))
    return tuple(sorted(losses))


def rollback_status(admitted, exact, after_admitted, after_exact):
    """Classify a transition and rollback without treating rejection as success."""
    if not admitted:
        return 'upgrade_rejected'
    if not exact:
        return 'upgrade_changed'
    if not after_admitted:
        return 'rollback_rejected'
    if not after_exact:
        return 'rollback_changed'
    return 'roundtrip_exact'
