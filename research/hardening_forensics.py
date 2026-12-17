"""Factor exact v1 proposals without introducing new repair semantics."""
from research.hardening_adjudication import candidate, replace_once

POLICIES = ('baseline', 'provenance', 'restrict_only', 'align_only', 'restrict', 'align')
OLD = '            record = self._records[current_id]\n            actors.append'
NEW = '            if current_id not in self._records:\n                raise KnowledgeError("provenance references missing ancestor")\n' + OLD


def source_for(source, policy):
    if policy == 'baseline':
        return source
    if policy == 'provenance':
        return replace_once(source, OLD, NEW)
    if policy in ('restrict_only', 'align_only'):
        return replace_once(candidate(source, policy.split('_')[0]), NEW, OLD)
    return candidate(source, policy)


def correction_policy(policy):
    return policy.split('_')[0]


def failure_sets(rows):
    """Per-node attribution, not causal interpretation of a test assertion."""
    return {node: sorted(policy for policy, nodes in rows.items() if node in nodes)
            for node in sorted(set().union(*rows.values()))}
