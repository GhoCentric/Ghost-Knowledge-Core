from research.chronology_integrity import (IDS, cases, snapshot, legal_coordinates,
    local_backward, order_feasible, brute_feasible)


def test_exhaustive_coordinates():
    counts = [0, 0]
    for choices, order in cases():
        s = snapshot(choices, order)
        assert order_feasible(s) == brute_feasible(s)
        for i, align in enumerate((False, True)):
            if legal_coordinates(choices, order, align):
                counts[i] += 1
                assert local_backward(s) and order_feasible(s)
    assert 0 < counts[0] < counts[1]


def test_missing_dependency_and_local_order():
    a, b, c = IDS
    s = snapshot(((None, None), ('x', a), ('whole', a)), IDS)
    assert local_backward(s) and order_feasible(s)
    s['records'][c]['equivalent_to'] = 'absent'
    assert not order_feasible(s) and not brute_feasible(s)
    s['records'][c]['equivalent_to'] = None
    s['actor_records']['a'] = [b, c, a]
    assert not local_backward(s) and not order_feasible(s)
