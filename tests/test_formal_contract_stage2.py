import ast
import json
from collections import Counter
from pathlib import Path
from research.formal_contract_stage2 import cases, violations, snapshot, record, O


def test_complete_finite_domains():
    counts = Counter()
    names = set()
    states = set()
    for name, state, expected in cases():
        family = name.split(':')[0]
        assert name not in names
        names.add(name)
        wire = json.dumps(state, sort_keys=True, allow_nan=False)
        assert (family, wire) not in states
        states.add((family, wire))
        counts[(family, not expected)] += 1
        assert violations(state) == expected, name
    assert counts == {('provenance', True): 4, ('provenance', False): 1020,
                      ('correction', True): 191, ('correction', False): 2006,
                      ('equivalence', True): 80, ('equivalence', False): 2225}
    assert list(cases()) == list(cases())


def test_missing_field_target():
    state = snapshot({O: record('a')})
    state['records'][O]['supersedes_fields'] = {'absent': ['x']}
    assert violations(state) == ['CORRECTION_TARGET']


def test_independence_and_structure():
    import research.formal_contract_stage2 as model
    tree = ast.parse(Path(model.__file__).read_text(encoding='utf-8'))
    assert {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import)
            for alias in node.names} == set()
    assert {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)} == {
        'collections', 'itertools', 'research.formal_contract_stage1'}
    functions = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    assert len(functions) == len(set(functions))
    assert not any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                   and node.func.id in {'eval', 'exec', '__import__'} for node in ast.walk(tree))
