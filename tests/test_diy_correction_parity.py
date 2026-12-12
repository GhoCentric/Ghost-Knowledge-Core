import json
import runpy
from pathlib import Path

import pytest

from research.diy_correction_parity import (
    DiyCorrectionError,
    DiyCorrectionWorld,
    _copy,
    _subset,
)
from research.diy_correction_parity_experiment import (
    CASES,
    _diy_case,
    _ghost_case,
    build_result,
    main,
)


@pytest.mark.parametrize("case", CASES)
def test_representative_cases_match_ghost(case):
    assert _diy_case(case) == _ghost_case(case)


def test_helpers_and_basic_validation():
    assert _copy({"x": [1]}) == {"x": [1]}
    with pytest.raises(DiyCorrectionError):
        _copy({"bad": {1, 2}})
    assert _subset({"nested": {"x": 1}}, {"nested": {"x": 1, "y": 2}})
    assert not _subset({"nested": {"x": 2}}, {"nested": {"x": 1}})
    assert not _subset({"missing": 1}, {"x": 1})
    assert not _subset({"nested": {"x": 1}}, {"nested": 7})

    w = DiyCorrectionWorld()
    with pytest.raises(DiyCorrectionError):
        w.observe("", "f", {"x": 1})
    with pytest.raises(DiyCorrectionError):
        w._get("missing")


def test_report_guards_and_cycle():
    w = DiyCorrectionWorld()
    src = w.observe("a", "f", {"x": 1, "y": 2})
    rep = w.report("a", "b", src, details={"x": 1})
    assert rep
    with pytest.raises(DiyCorrectionError, match="unavailable"):
        w.report("a", "c", src, details={"z": 1})
    with pytest.raises(DiyCorrectionError, match="cycle"):
        w.report("b", "a", rep)


def test_whole_and_field_validation_paths():
    w = DiyCorrectionWorld()
    old = w.observe("a", "f", {"x": 1, "y": 2})
    other = w.observe("a", "g", {"x": 1})

    with pytest.raises(DiyCorrectionError, match="fact lineage"):
        w.observe("a", "f", {"x": 2}, supersedes=[other])
    with pytest.raises(DiyCorrectionError, match="invalid field"):
        w.observe("a", "f", {"x": 2}, supersedes_fields={old: []})
    with pytest.raises(DiyCorrectionError, match="field missing"):
        w.observe("a", "f", {"x": 2}, supersedes_fields={old: ["missing"]})

    w.observe("a", "f", {"x": 2}, supersedes_fields={old: ["x"]})
    with pytest.raises(DiyCorrectionError, match="field already"):
        w.observe("a", "f", {"x": 3}, supersedes_fields={old: ["x"]})


def test_restore_validation_and_equivalent_metadata():
    w = DiyCorrectionWorld()
    old = w.observe("a", "f", {"x": 1})
    snap = w.snapshot()

    bad = json.loads(json.dumps(snap))
    bad["version"] = 999
    with pytest.raises(DiyCorrectionError, match="unsupported"):
        DiyCorrectionWorld.restore(bad)

    bad = json.loads(json.dumps(snap))
    bad["actor_records"]["a"] = []
    with pytest.raises(DiyCorrectionError, match="corrupt"):
        DiyCorrectionWorld.restore(bad)

    # Observation cannot carry equivalent metadata.
    bad = json.loads(json.dumps(snap))
    bad["records"][old]["equivalent_to"] = old
    with pytest.raises(DiyCorrectionError, match="only valid on reports"):
        DiyCorrectionWorld.restore(bad)


def test_restore_duplicate_supersession_detection():
    w = DiyCorrectionWorld()
    old = w.observe("a", "f", {"x": 1})
    r1 = w.observe("a", "f", {"x": 2})
    r2 = w.observe("a", "f", {"x": 3})
    bad = w.snapshot()
    bad["records"][r1]["supersedes"] = [old]
    bad["records"][r2]["supersedes"] = [old]
    with pytest.raises(DiyCorrectionError, match="more than once"):
        DiyCorrectionWorld.restore(bad)


def test_experiment_reports_parity_without_winner():
    result = build_result()
    assert result["winner"] == "NONE"
    assert result["all_parity"] is True
    assert len(result["rows"]) == len(CASES)


def test_cli_paths(capsys):
    main()
    assert json.loads(capsys.readouterr().out)["experiment"] == "diy_correction_parity_v1"
    path = (
        Path(__file__).resolve().parents[1]
        / "research"
        / "diy_correction_parity_experiment.py"
    )
    runpy.run_path(str(path), run_name="__main__")
    assert json.loads(capsys.readouterr().out)["experiment"] == "diy_correction_parity_v1"


def test_equivalent_late_delivery_is_history_not_second_active_field_edge():
    w = DiyCorrectionWorld()
    old = w.observe("a", "f", {"shirt": "blue", "direction": "west"})
    b_old = w.report("a", "b", old)
    a_new = w.observe(
        "a", "f", {"shirt": "gray"},
        supersedes_fields={old: ["shirt"]},
    )
    c_new = w.report("a", "c", a_new, details={"shirt": "gray"})
    first = w.report(
        "c", "b", c_new, details={"shirt": "gray"},
        supersedes_fields={b_old: ["shirt"]},
    )
    late = w.report(
        "a", "b", a_new, details={"shirt": "gray"},
        supersedes_fields={b_old: ["shirt"]},
    )

    history = {item["id"]: item for item in w.view("b")}
    assert history[late]["equivalent_to"] == first
    assert history[late]["current"] is False

    current = w.view("b", current_only=True)
    assert [item["details"] for item in current] == [
        {"direction": "west"},
        {"shirt": "gray"},
    ]


def test_remaining_diy_correction_validation_paths():
    w = DiyCorrectionWorld()
    owned = w.observe("a", "f", {"x": 1})
    with pytest.raises(DiyCorrectionError, match="does not possess"):
        w.report("wrong_actor", "b", owned)

    w = DiyCorrectionWorld()
    target = w.observe("a", "f", {"x": 1})
    r1 = w.observe("a", "f", {"x": 2})
    r2 = w.observe("a", "f", {"x": 3})
    w.records[r1]["supersedes_fields"] = {target: ["x"]}
    w.records[r2]["supersedes_fields"] = {target: ["x"]}
    with pytest.raises(DiyCorrectionError, match="field superseded more than once"):
        w._field_index("a")

    w = DiyCorrectionWorld()
    other_fact = w.observe("a", "other", {"x": 1})
    with pytest.raises(DiyCorrectionError, match="fact lineage mismatch"):
        w.observe("a", "f", {"x": 2}, supersedes_fields={other_fact: ["x"]})

    w = DiyCorrectionWorld()
    old = w.observe("a", "f", {"x": 1, "y": 2})
    w.observe("a", "f", {"x": 2, "y": 2}, supersedes=[old])
    with pytest.raises(DiyCorrectionError, match="already superseded"):
        w.observe("a", "f", {"y": 3}, supersedes_fields={old: ["y"]})

    w = DiyCorrectionWorld()
    a_old = w.observe("a", "f", {"shirt": "blue"})
    b_old = w.report("a", "b", a_old)
    gray = w.observe("a", "f", {"shirt": "gray"}, supersedes_fields={a_old: ["shirt"]})
    w.report("a", "b", gray, details={"shirt": "gray"}, supersedes_fields={b_old: ["shirt"]})
    navy_source = w.observe("a", "f", {"shirt": "navy"})
    with pytest.raises(DiyCorrectionError, match="field already superseded"):
        w.report("a", "b", navy_source, details={"shirt": "navy"}, supersedes_fields={b_old: ["shirt"]})

    w = DiyCorrectionWorld()
    a_old = w.observe("a", "f", {"shirt": "blue"})
    b_old = w.report("a", "b", a_old)
    gray = w.observe("a", "f", {"shirt": "gray"}, supersedes_fields={a_old: ["shirt"]})
    first = w.report("a", "b", gray, details={"shirt": "gray"}, supersedes_fields={b_old: ["shirt"]})
    w.records[first]["fact_id"] = "corrupt_fact"
    late_source = w.observe("a", "f", {"shirt": "gray"})
    with pytest.raises(DiyCorrectionError, match="field already superseded"):
        w.report("a", "b", late_source, details={"shirt": "gray"}, supersedes_fields={b_old: ["shirt"]})

    w = DiyCorrectionWorld()
    only = w.observe("a", "f", {"shirt": "blue"})
    w.observe("a", "f", {"shirt": "gray"}, supersedes_fields={only: ["shirt"]})
    current_ids = {item["id"] for item in w.view("a", current_only=True)}
    assert only not in current_ids


def test_remaining_restore_equivalent_validation_paths():
    w = DiyCorrectionWorld()
    obs = w.observe("a", "f", {"x": 1})
    bad = w.snapshot()
    bad["records"][obs]["actor"] = "b"
    with pytest.raises(DiyCorrectionError, match="actor mismatch"):
        DiyCorrectionWorld.restore(bad)

    w = DiyCorrectionWorld()
    s1 = w.observe("a", "f", {"x": 1})
    s2 = w.observe("a", "f", {"x": 1})
    r1 = w.report("a", "b", s1)
    r2 = w.report("a", "b", s2)

    bad = w.snapshot()
    bad["records"][r1]["equivalent_to"] = r2
    bad["records"][r2]["equivalent_to"] = r1
    with pytest.raises(DiyCorrectionError, match="cannot chain"):
        DiyCorrectionWorld.restore(bad)

    bad = w.snapshot()
    bad["records"][r2]["equivalent_to"] = r1
    bad["records"][r1]["fact_id"] = "other_fact"
    with pytest.raises(DiyCorrectionError, match="actor/fact mismatch"):
        DiyCorrectionWorld.restore(bad)

    bad = w.snapshot()
    bad["records"][r2]["equivalent_to"] = r1
    bad["records"][r1]["details"] = {"x": 999}
    with pytest.raises(DiyCorrectionError, match="payload mismatch"):
        DiyCorrectionWorld.restore(bad)


def test_parity_case_helpers_reject_unknown_case():
    with pytest.raises(AssertionError):
        _ghost_case("not_a_case")
    with pytest.raises(AssertionError):
        _diy_case("not_a_case")


def test_rejection_case_false_paths_are_exercised(monkeypatch):
    from research import diy_correction_parity_experiment as exp

    original_ghost_observe = exp.KnowledgeWorld.observe
    ghost_calls = {"count": 0}

    def ghost_observe_without_final_rejection(self, *args, **kwargs):
        ghost_calls["count"] += 1
        if ghost_calls["count"] == 3:
            return "synthetic_ghost_record"
        return original_ghost_observe(self, *args, **kwargs)

    monkeypatch.setattr(exp.KnowledgeWorld, "observe", ghost_observe_without_final_rejection)
    assert exp._ghost_case("double_supersede_reject") is False

    monkeypatch.setattr(exp.KnowledgeWorld, "observe", original_ghost_observe)
    original_diy_observe = exp.DiyCorrectionWorld.observe
    diy_calls = {"count": 0}

    def diy_observe_without_final_rejection(self, *args, **kwargs):
        diy_calls["count"] += 1
        if diy_calls["count"] == 3:
            return "synthetic_diy_record"
        return original_diy_observe(self, *args, **kwargs)

    monkeypatch.setattr(exp.DiyCorrectionWorld, "observe", diy_observe_without_final_rejection)
    assert exp._diy_case("double_supersede_reject") is False


def test_partial_rejection_case_false_paths_are_exercised(monkeypatch):
    from research import diy_correction_parity_experiment as exp

    original_ghost_observe = exp.KnowledgeWorld.observe
    ghost_calls = {"count": 0}

    def ghost_observe_without_final_rejection(self, *args, **kwargs):
        ghost_calls["count"] += 1
        if ghost_calls["count"] == 3:
            return "synthetic_ghost_record"
        return original_ghost_observe(self, *args, **kwargs)

    monkeypatch.setattr(exp.KnowledgeWorld, "observe", ghost_observe_without_final_rejection)
    assert exp._ghost_case("partial_duplicate_reject") is False

    monkeypatch.setattr(exp.KnowledgeWorld, "observe", original_ghost_observe)
    original_diy_observe = exp.DiyCorrectionWorld.observe
    diy_calls = {"count": 0}

    def diy_observe_without_final_rejection(self, *args, **kwargs):
        diy_calls["count"] += 1
        if diy_calls["count"] == 3:
            return "synthetic_diy_record"
        return original_diy_observe(self, *args, **kwargs)

    monkeypatch.setattr(exp.DiyCorrectionWorld, "observe", diy_observe_without_final_rejection)
    assert exp._diy_case("partial_duplicate_reject") is False


def test_restore_valid_equivalent_record_then_continues_same_actor_loop():
    w = DiyCorrectionWorld()

    old = w.observe("a", "f", {"shirt": "blue", "direction": "west"})
    b_old = w.report("a", "b", old)

    a_new = w.observe(
        "a", "f", {"shirt": "gray"},
        supersedes_fields={old: ["shirt"]},
    )
    c_new = w.report("a", "c", a_new, details={"shirt": "gray"})

    active = w.report(
        "c", "b", c_new, details={"shirt": "gray"},
        supersedes_fields={b_old: ["shirt"]},
    )
    late = w.report(
        "a", "b", a_new, details={"shirt": "gray"},
        supersedes_fields={b_old: ["shirt"]},
    )

    history = {item["id"]: item for item in w.view("b")}
    assert history[late]["equivalent_to"] == active

    # Add another same-actor record *after* the valid equivalent record.
    # Restore must validate the equivalent marker, then continue the inner
    # actor-record loop to this later record.
    tail = w.observe("b", "tail_fact", {"note": "after_equivalent"})
    assert tail

    snap = w.snapshot()
    restored = DiyCorrectionWorld.restore(snap)
    assert restored.snapshot() == snap
