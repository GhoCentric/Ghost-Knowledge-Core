import pytest
from research.hardening_forensics import source_for, correction_policy, failure_sets, OLD, NEW, POLICIES
from research.hardening_adjudication import candidate

SOURCE = OLD + '''
        already_superseded, _ = self._actor_supersession_indexes(actor)
            if record_id in already_superseded:
                if old_id in superseded_by:
                    raise KnowledgeError("cannot partially supersede fully superseded record")'''


def test_factorization():
    assert source_for(SOURCE, 'baseline') == SOURCE
    assert source_for(SOURCE, 'provenance') == SOURCE.replace(OLD, NEW)
    for policy in ('restrict', 'align'):
        assert source_for(SOURCE, policy) == candidate(SOURCE, policy)
        assert source_for(SOURCE, policy+'_only').replace(OLD, NEW) == candidate(SOURCE, policy)
    with pytest.raises(ValueError):
        source_for(SOURCE, 'bad')
    assert [correction_policy(p) for p in POLICIES] == ['baseline','provenance','restrict','align','restrict','align']


def test_failure_sets():
    assert failure_sets({'a': {'x','y'}, 'b': {'x'}, 'c': set()}) == {'x':['a','b'], 'y':['a']}
    assert failure_sets({'a': set()}) == {}
