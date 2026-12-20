"""Research-only correction policy oracle; assumes well-shaped snapshots."""

from itertools import product

MODES = ('none', 'whole', 'x', 'y', 'xy', 'both')
FIELDS = {'none': (), 'whole': (), 'x': ('x',), 'y': ('y',),
          'xy': ('x', 'y'), 'both': ('x',), 'z': ('z',), 'xx': ('x', 'x')}


def corrected_snapshot(state, labels, policy):
    """Preserve the old contract labels; repair same-event overlap in align."""
    if policy != 'align' or 'WHOLE_FIELD_OVERLAP' not in labels:
        return bool(labels)
    if set(labels) - {'WHOLE_FIELD_OVERLAP'}:
        return True
    for ids in state['actor_records'].values():
        whole = set()
        for rid in ids:
            row = state['records'][rid]
            current = set(row['supersedes'])
            if (whole | current).intersection(row['supersedes_fields']):
                return True
            whole.update(current)
    return False


def target_allowed(first, second, policy):
    """Independent two-event coordinate rule, not computed from snapshot labels."""
    if first in ('both', 'z', 'xx') or second in ('both', 'z', 'xx'):
        return False
    if first == 'none' or second == 'none':
        return True
    if first == 'whole':
        return False
    if second == 'whole':
        return policy == 'align'
    return not set(FIELDS[first]).intersection(FIELDS[second])


def schedule_allowed(first, second, policy):
    """Each target independently constrains the atomic event pair."""
    return all(target_allowed(a, b, policy) for a, b in zip(first, second))


def coordinates():
    """Two earlier targets, two subsequent correction events."""
    for values in product(MODES, repeat=4):
        yield values[:2], values[2:]
    # Explicit malformed multiplicity and missing-field probes outside grid.
    for mode in ('z', 'xx'):
        yield (mode, 'none'), ('none', 'none')
        yield ('none', 'none'), ('none', mode)


def edges(modes, targets):
    whole = []
    fields = {}
    for target, mode in zip(targets, modes):
        if mode in ('whole', 'both'):
            whole.append(target)
        if FIELDS[mode]:
            fields[target] = list(FIELDS[mode])
    return dict(supersedes=whole, supersedes_fields=fields)
