"""Research-only source proposals and independent policy coordinates."""

def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('nonunique source anchor')
    return source.replace(old, new, 1)


def candidate(source, policy):
    source = replace_once(source, '            record = self._records[current_id]\n            actors.append', '            if current_id not in self._records:\n                raise KnowledgeError("provenance references missing ancestor")\n            record = self._records[current_id]\n            actors.append')
    if policy == 'restrict':
        source = replace_once(source, '        already_superseded, _ = self._actor_supersession_indexes(actor)', '        already_superseded, field_index = self._actor_supersession_indexes(actor)')
        return replace_once(source, '            if record_id in already_superseded:\n', '            if record_id in field_index:\n                raise KnowledgeError("cannot wholly supersede a partially superseded record")\n            if record_id in already_superseded:\n')
    if policy == 'align':
        return replace_once(source, '                if old_id in superseded_by:\n                    raise KnowledgeError("cannot partially supersede fully superseded record")', '                if old_id in superseded_by:\n                    order = self._actor_records[record["actor"]]\n                    if order.index(replacement_id) >= order.index(superseded_by[old_id]):\n                        raise KnowledgeError("cannot partially supersede fully superseded record")')
    raise ValueError('unknown policy')


def expected_snapshot(state, labels, policy):
    """Independent temporal rule using actor-local append order, not ID order."""
    if policy != 'align' or 'WHOLE_FIELD_OVERLAP' not in labels:
        return bool(labels)
    other = set(labels) - {'WHOLE_FIELD_OVERLAP'}
    if other:
        return True
    for ids in state['actor_records'].values():
        whole = set()
        for rid in ids:
            r = state['records'][rid]
            if whole.intersection(r['supersedes_fields']):
                return True
            whole.update(r['supersedes'])
    return False


def expected_event(name, index, event, policy):
    if policy == 'align' and index == 9 and name.startswith('correction:'):
        first, second = name.split(':')[-2:]
        if first in ('x', 'y') and second == 'whole':
            return dict(event, outcome='append')
    return event
