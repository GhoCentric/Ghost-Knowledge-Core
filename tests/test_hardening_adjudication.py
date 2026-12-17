import pytest
from research.hardening_adjudication import candidate, expected_snapshot, expected_event, replace_once

SOURCE = '''            record = self._records[current_id]
            actors.append
        already_superseded, _ = self._actor_supersession_indexes(actor)
            if record_id in already_superseded:
                if old_id in superseded_by:
                    raise KnowledgeError("cannot partially supersede fully superseded record")'''

def test_proposals():
    assert 'missing ancestor' in candidate(SOURCE, 'restrict')
    assert 'field_index' in candidate(SOURCE, 'restrict')
    assert 'order.index' in candidate(SOURCE, 'align')
    with pytest.raises(ValueError):
        candidate(SOURCE, 'unknown')
    with pytest.raises(ValueError):
        replace_once('xx', 'x', 'y')
    with pytest.raises(ValueError):
        replace_once('', 'x', 'y')


def test_policy():
    s = {'actor_records': {'a': ['p', 'w']}, 'records': {'p': {'supersedes': [], 'supersedes_fields': {'o':['x']}}, 'w': {'supersedes':['o'], 'supersedes_fields': {}}}}
    labels = ['WHOLE_FIELD_OVERLAP']
    assert expected_snapshot(s, labels, 'restrict')
    assert not expected_snapshot(s, [], 'align')
    assert expected_snapshot(s, labels+['OTHER'], 'align')
    assert not expected_snapshot(s, labels, 'align')
    s['actor_records']['a'].reverse()
    assert expected_snapshot(s, labels, 'align')
    e = {'outcome':'reject'}
    assert expected_event('correction:observe:report:x:whole', 9, e, 'align')['outcome'] == 'append'
    assert expected_event('correction:observe:report:y:whole', 9, e, 'align')['outcome'] == 'append'
    for name, index, policy in [('other',9,'align'),('correction:a:b:x:whole',8,'align'),('correction:a:b:x:whole',9,'restrict'),('correction:a:b:whole:x',9,'align'),('correction:a:b:x:y',9,'align')]:
        assert expected_event(name,index,e,policy) is e
