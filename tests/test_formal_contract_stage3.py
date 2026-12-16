from collections import Counter
from copy import deepcopy
from research.formal_contract_stage2 import violations
from research.formal_contract_stage3 import (ACTORS, cases, empty, expected_step,
    visible, historical_changes, affected_actor)


def test_finite_traces_and_expected_states():
    traces = list(cases())
    assert len(traces) == len({name for name, _ in traces}) == 273
    assert traces == list(cases())
    totals = Counter()
    for name, steps in traces:
        state = empty()
        for e in steps:
            after, rid = expected_step(state, e)
            assert not violations(after), (name, e)
            assert not historical_changes(state, after)
            totals[e['outcome']] += 1
            if e['outcome'] in ('reject', 'retry'):
                assert after == state
            if e['outcome'] == 'retry':
                assert rid in state['records']
            for actor in ACTORS:
                for current in (False, True):
                    if actor != affected_actor(e):
                        assert visible(state, actor, current) == visible(after, actor, current)
            state = after
    assert totals == {'append': 2420, 'reject': 294, 'retry': 4, 'equivalent': 1}


def test_observable_projection_and_history():
    traces = dict(cases())
    state = empty()
    for e in traces['correction:observe:observe:x:y']:
        state, _ = expected_step(state, e)
    assert visible(state, 'b', True)['items'] == [
        {'id': 'obs_000002', 'kind': 'observation', 'details': {'x': 9}},
        {'id': 'obs_000005', 'kind': 'observation', 'details': {'x': 3, 'y': 4}},
        {'id': 'obs_000006', 'kind': 'observation', 'details': {'x': 5, 'y': 6}},
    ]
    assert len(visible(state, 'b', False)['items']) == 4
    assert visible(state, 'd', True)['items'] == []
    mutated = deepcopy(state)
    mutated['records']['obs_000001']['details']['x'] = 100
    assert historical_changes(state, mutated) == ['obs_000001']
    assert historical_changes(state, state) == []
