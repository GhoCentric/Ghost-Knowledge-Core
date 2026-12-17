import json

import pytest

from research.residual_complexity_attribution import (
    CATEGORIES,
    _add,
    _assert_exact,
    _attribute_file,
    build_result,
    main,
)


def test_result_is_exhaustive_and_exact():
    result = build_result()

    assert result["winner"] == "NONE"
    assert result["ghost"]["unmapped_symbols"] == []
    assert result["flattened_diy"]["unmapped_symbols"] == []
    assert result["ghost"]["raw"] == result["ghost"]["attributed"]
    assert result["flattened_diy"]["raw"] == result["flattened_diy"]["attributed"]

    # Historical constants are checked against the pinned historical cohort.
    # Live attribution must reconcile against independently counted source nodes.
    from pathlib import Path
    import ast

    tree = ast.parse((Path(__file__).resolve().parents[1] / "ghost_knowledge/core.py").read_text())
    nodes = list(ast.walk(tree))
    assert result["ghost"]["raw"]["ast_statements"] == len([n for n in nodes if isinstance(n, ast.stmt)])
    decision_names = {"If", "For", "While", "Try", "BoolOp", "comprehension"}
    assert result["ghost"]["raw"]["decision_nodes"] == len([n for n in nodes if type(n).__name__ in decision_names])
    assert result["flattened_diy"]["raw"]["ast_statements"] == 266
    assert result["flattened_diy"]["raw"]["decision_nodes"] == 100

    assert set(result["ghost"]["categories"]) == set(CATEGORIES)
    assert set(result["flattened_diy"]["categories"]) == set(CATEGORIES)


def test_residual_reconciles_exactly():
    result = build_result()

    for key in ("ast_statements", "decision_nodes"):
        assert (
            sum(row[key] for row in result["residual_ghost_minus_flat"].values())
            == result["totals"]["residual"][key]
        )


def test_known_responsibility_presence():
    result = build_result()
    ghost = result["ghost"]["categories"]
    flat = result["flattened_diy"]["categories"]

    assert ghost["world_truth_registry"]["ast_statements"] > 0
    assert flat["world_truth_registry"]["ast_statements"] == 0
    assert ghost["correction_integrity"]["decision_nodes"] > 0
    assert flat["correction_integrity"]["decision_nodes"] > 0
    assert ghost["persistence_restore"]["ast_statements"] > 0
    assert flat["persistence_restore"]["ast_statements"] > 0


def test_add_rejects_unknown_category():
    bucket = {
        category: {"ast_statements": 0, "decision_nodes": 0}
        for category in CATEGORIES
    }
    with pytest.raises(ValueError, match="unknown category"):
        _add(bucket, "not_a_category", {"ast_statements": 1, "decision_nodes": 0})


def test_assert_exact_rejects_unmapped_and_mismatch():
    with pytest.raises(ValueError, match="unmapped"):
        _assert_exact(
            {
                "unmapped_symbols": ["x"],
                "raw": {"ast_statements": 0, "decision_nodes": 0},
                "attributed": {"ast_statements": 0, "decision_nodes": 0},
            }
        )

    with pytest.raises(ValueError, match="attribution mismatch"):
        _assert_exact(
            {
                "unmapped_symbols": [],
                "raw": {"ast_statements": 1, "decision_nodes": 0},
                "attributed": {"ast_statements": 0, "decision_nodes": 0},
            }
        )


def test_cli(capsys):
    main()
    parsed = json.loads(capsys.readouterr().out)
    assert parsed["experiment"] == "ghost_residual_complexity_attribution_v1"


def test_synthetic_unmapped_and_scaffolding_paths(tmp_path, monkeypatch):
    import research.residual_complexity_attribution as module

    source = (
        "VALUE = 1\n\n"
        "def unmapped_top_level():\n"
        "    return 1\n\n"
        "class Synthetic:\n"
        "    FLAG = 1\n\n"
        "    def unmapped_method(self):\n"
        "        return 2\n"
    )
    candidate = tmp_path / "synthetic.py"
    candidate.write_text(source, encoding="utf-8")

    monkeypatch.setattr(module, "ROOT", tmp_path)
    result = module._attribute_file(candidate, kind="ghost")

    assert "unmapped_top_level" in result["unmapped_symbols"]
    assert "Synthetic.unmapped_method" in result["unmapped_symbols"]
    assert result["categories"]["module_scaffolding"]["ast_statements"] > 0


def test_module_dunder_main_path(capsys):
    import runpy

    runpy.run_module(
        "research.residual_complexity_attribution",
        run_name="__main__",
    )
    parsed = json.loads(capsys.readouterr().out)
    assert parsed["experiment"] == "ghost_residual_complexity_attribution_v1"
