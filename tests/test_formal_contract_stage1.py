from research.formal_contract_stage1 import cases, subset, violations


def test_finite_oracle():
    rows = cases()
    assert len(rows) == 24
    assert len({name for name, _, _ in rows}) == len(rows)
    assert rows == cases()
    for name, state, expected in rows:
        assert violations(state) == expected, name


def test_nested_payload():
    assert subset({'a': {'b': 1}}, {'a': {'b': 1, 'c': 2}})
    assert not subset({'a': {'b': 1}}, {'a': 1})
    assert not subset({'absent': 1}, {})
    assert not subset({'a': {'b': 2}}, {'a': {'b': 1}})
