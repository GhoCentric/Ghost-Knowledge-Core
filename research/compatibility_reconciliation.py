"""Research-only alternative: native diagnostics first, normalized graph validation."""
from collections.abc import Mapping
import sys
import types
from research.targeted_repair import candidate_source as previous_source, require_equivalent_witness
from research.hardening_adjudication import replace_once
from research.structural_integrity import shape_issues
from research.chronology_integrity_v2 import edges, feasible


def value_equal(a, b):
    """Fast built-in dispatch; retain the prior typed Mapping semantics."""
    t, u = type(a), type(b)
    if t is bool:
        return a is b
    if t is int or t is float:
        return (u is int or u is float) and a == b
    if a is None:
        return b is None
    if t is str and u is str:
        return a == b
    if t is dict and u is dict:
        if a.keys() != b.keys():
            return False
        for k, v in a.items():
            if not value_equal(v, b[k]):
                return False
        return True
    if t is list and u is list:
        if len(a) != len(b):
            return False
        for x, y in zip(a, b):
            if not value_equal(x, y):
                return False
        return True
    if isinstance(a, Mapping):
        return isinstance(b, Mapping) and a.keys() == b.keys() and all(value_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(value_equal(x, y) for x, y in zip(a, b))
    return isinstance(a, str) and isinstance(b, str) and a == b


def normalized_state(w):
    """Read-only references to the newly constructed, not-yet-exposed world."""
    return dict(snapshot_version=w.SNAPSHOT_VERSION, facts=w._facts, records=w._records,
                actor_records=w._actor_records, obs_counter=w._obs_counter, report_counter=w._report_counter)


def validate_normalized(w, original_version, error):
    s = normalized_state(w)
    if type(original_version) is not int:
        raise error('unsupported snapshot version representation')
    issues = shape_issues(s)
    if issues:
        raise error('normalized structural validation: ' + ','.join(issues))
    if not feasible(s['records'], set().union(*edges(s).values())):
        raise error('infeasible chronological dependencies')
    require_equivalent_witness(s, error)


def candidate_source(base):
    return replace_once(previous_source(base), 'from research.targeted_repair import value_equal',
                        'from research.compatibility_reconciliation import value_equal')


def candidate_module(base, source_path):
    s = candidate_source(base)
    source_path.write_text(s)
    m = types.ModuleType('reconciliation_candidate')
    m.__file__ = str(source_path.resolve())
    sys.modules[m.__name__] = m
    exec(compile(s, m.__file__, 'exec'), m.__dict__)

    class ReconciledWorld(m.KnowledgeWorld):
        @classmethod
        def restore(cls, snapshot):
            # The original diagnostic and migration order is retained. The
            # fallback only handles native lookup/type faults from bad input.
            try:
                w = super().restore(snapshot)
            except (KeyError, TypeError, AttributeError) as exc:
                if shape_issues(snapshot):
                    raise m.KnowledgeError('malformed snapshot structure') from exc
                raise
            validate_normalized(w, snapshot['snapshot_version'], m.KnowledgeError)
            return w

    m.KnowledgeWorld = ReconciledWorld
    return m
