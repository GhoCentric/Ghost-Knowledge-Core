from research.correction_failure_classification import (
    BEHAVIOR,
    COMPAT,
    INTEGRITY,
    PERSISTENCE,
    ROWS,
    build_result,
)


def test_all_27_failures_are_classified_once():
    result = build_result()
    assert result["failed_invariants"] == 27
    assert len(ROWS) == 27
    assert len({nodeid for nodeid, _, _ in ROWS}) == 27


def test_categories_are_closed_and_conservative():
    allowed = {BEHAVIOR, INTEGRITY, PERSISTENCE, COMPAT}
    assert {category for _, category, _ in ROWS} <= allowed
    result = build_result()
    assert sum(result["counts"].values()) == 27
    assert result["counts"][BEHAVIOR] >= 1
    assert result["counts"][INTEGRITY] >= 1
    assert result["counts"][PERSISTENCE] >= 1
    assert result["counts"][COMPAT] >= 1


def test_compatibility_blocked_is_not_claimed_as_substantive_parity():
    result = build_result()
    assert any("not counted as substantive DIY parity" in rule for rule in result["rules"])


def test_classification_module_main_path(capsys):
    import json
    import runpy
    from pathlib import Path

    path = (
        Path(__file__).resolve().parents[1]
        / "research"
        / "correction_failure_classification.py"
    )
    runpy.run_path(str(path), run_name="__main__")
    result = json.loads(capsys.readouterr().out)
    assert result["audit"] == "correction_failure_classification_v1"
    assert result["failed_invariants"] == 27
