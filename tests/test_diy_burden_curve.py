import json
import runpy
from pathlib import Path

import pytest

from research.diy_burden_curve import (
    CurveError,
    Stage0Local,
    Stage1Reports,
    Stage2SubsetGuard,
    Stage3Provenance,
    Stage4RetryCycle,
    Stage5WholeCorrection,
    Stage6DownstreamIsolation,
    Stage7Persistence,
    Stage8PartialFields,
    Stage9OutOfOrderEquivalent,
    Stage10BaselineNamespace,
    _copy,
    _subset,
)
from research.diy_burden_curve_experiment import build_result, main


def test_helpers():
    assert _copy({"x": [1]}) == {"x": [1]}
    with pytest.raises(CurveError):
        _copy({"bad": {1, 2}})
    assert _subset({"a": 1}, {"a": 1, "b": 2})
    assert not _subset({"a": 2}, {"a": 1})


def test_stage0_local():
    s = Stage0Local()
    rid = s.observe("a", "f", {"x": 1})
    assert s.view("a")[0]["id"] == rid
    with pytest.raises(CurveError):
        s.observe("", "f", {"x": 1})


def test_stage1_reports():
    s = Stage1Reports()
    rid = s.observe("a", "f", {"x": 1})
    out = s.report("a", "b", rid)
    assert s.view("b")[0]["id"] == out
    with pytest.raises(CurveError):
        s.report("x", "b", rid)


def test_stage2_subset_guard():
    s = Stage2SubsetGuard()
    rid = s.observe("a", "f", {"x": 1, "y": 2})
    s.report("a", "b", rid, {"x": 1})
    with pytest.raises(CurveError):
        s.report("a", "c", rid, {"z": 3})


def test_stage3_provenance():
    s = Stage3Provenance()
    a = s.observe("a", "f", {"x": 1})
    b = s.report("a", "b", a)
    c = s.report("b", "c", b)
    assert s._find("c", c)["provenance"] == ["a", "b", "c"]


def test_stage4_retry_cycle():
    s = Stage4RetryCycle()
    a = s.observe("a", "f", {"x": 1})
    b = s.report("a", "b", a)
    assert s.report("a", "b", a) == b
    with pytest.raises(CurveError):
        s.report("b", "a", b)


def test_stage5_whole_correction():
    s = Stage5WholeCorrection()
    old = s.observe("a", "f", {"shirt": "blue"})
    new = s.observe("a", "f", {"shirt": "gray"}, supersedes=old)
    assert s.view("a")[0]["id"] == new
    with pytest.raises(CurveError):
        s.observe("a", "g", {"shirt": "x"}, supersedes=new)


def test_stage6_downstream_isolation():
    s = Stage6DownstreamIsolation()
    old = s.observe("a", "f", {"shirt": "blue"})
    down = s.report("a", "b", old)
    s.observe("a", "f", {"shirt": "gray"}, supersedes=old)
    assert s.correction_is_local("a", "b")
    assert s._find("b", down)["details"]["shirt"] == "blue"


def test_stage7_persistence():
    s = Stage7Persistence()
    s.observe("a", "f", {"x": 1})
    snap = s.snapshot()
    assert Stage7Persistence.restore(snap).snapshot() == snap
    bad = dict(snap)
    bad["version"] = 999
    with pytest.raises(CurveError):
        Stage7Persistence.restore(bad)


def test_stage8_partial_fields():
    s = Stage8PartialFields()
    old = s.observe("a", "f", {"shirt": "blue", "face": True})
    s.observe_partial(
        "a", "f", {"shirt": "gray"}, target_id=old, fields=["shirt"]
    )
    items = s.view("a")
    assert any(i["details"] == {"face": True} for i in items)
    assert any(i["details"] == {"shirt": "gray"} for i in items)
    with pytest.raises(CurveError):
        s.observe_partial("a", "f", {"x": 1}, target_id=old, fields=["missing"])


def test_stage9_equivalent():
    s = Stage9OutOfOrderEquivalent()
    one = s.observe("a", "f", {"shirt": "gray"})
    two = s.observe("a", "f", {"shirt": "gray"})
    s.mark_equivalent("a", two, one)
    current = s.view("a")
    assert len(current) == 1
    with pytest.raises(CurveError):
        three = s.observe("a", "f", {"shirt": "blue"})
        s.mark_equivalent("a", three, one)


def test_stage10_baseline_namespace_and_restore():
    s = Stage10BaselineNamespace()
    s.seed_baseline("guard", {"role": "police"})
    s.observe("guard", "f", {"shirt": "gray"})
    assert s.full_view("guard")["baseline"] == {"role": "police"}
    snap = s.snapshot()
    restored = Stage10BaselineNamespace.restore(snap)
    assert restored.full_view("guard") == s.full_view("guard")


def test_curve_metrics_are_cumulative_and_no_winner():
    result = build_result()
    assert result["winner"] == "NONE"
    assert len(result["rows"]) == 11
    lines = [r["metrics"]["nonblank_noncomment_lines"] for r in result["rows"]]
    assert lines == sorted(lines)
    assert result["rows"][0]["delta_from_previous"] is None
    assert result["rows"][-1]["requirement"] == "baseline_vs_acquired_namespace"


def test_cli_paths(capsys):
    main()
    assert json.loads(capsys.readouterr().out)["experiment"] == "diy_burden_curve_v1"
    path = (
        Path(__file__).resolve().parents[1]
        / "research"
        / "diy_burden_curve_experiment.py"
    )
    runpy.run_path(str(path), run_name="__main__")
    assert json.loads(capsys.readouterr().out)["experiment"] == "diy_burden_curve_v1"


def test_burden_curve_remaining_validation_branches():
    # Recursive subset: mapping candidate against non-mapping source.
    assert not _subset({"nested": {"x": 1}}, {"nested": 7})

    # Stage 3: provenance path still rejects invented information.
    s3 = Stage3Provenance()
    s3_source = s3.observe("a", "f", {"x": 1})
    with pytest.raises(CurveError, match="invents information"):
        s3.report("a", "b", s3_source, {"x": 2})

    # Stage 4: exercise a nonmatching existing listener record, then reject invention.
    s4 = Stage4RetryCycle()
    s4_source = s4.observe("a", "f", {"x": 1})
    s4.observe("b", "other", {"y": 2})
    delivered = s4.report("a", "b", s4_source)
    assert delivered
    with pytest.raises(CurveError, match="invents information"):
        s4.report("a", "c", s4_source, {"x": 2})

    # Stage 5: already-superseded rejection.
    s5 = Stage5WholeCorrection()
    old = s5.observe("a", "f", {"x": 1})
    replacement = s5.observe("a", "f", {"x": 2}, supersedes=old)
    assert replacement
    with pytest.raises(CurveError, match="already superseded"):
        s5.observe("a", "f", {"x": 3}, supersedes=old)

    # Stage 5 report: cycle, invented information, and exact retry.
    source = s5.observe("speaker", "g", {"x": 1})
    report = s5.report("speaker", "listener", source)
    assert s5.report("speaker", "listener", source) == report
    with pytest.raises(CurveError, match="provenance cycle"):
        s5.report("listener", "speaker", report)
    with pytest.raises(CurveError, match="invents information"):
        s5.report("speaker", "other", source, {"x": 9})

    # Stage 8: wrong fact lineage and full hiding of an old one-field record.
    s8 = Stage8PartialFields()
    target = s8.observe("a", "f", {"shirt": "blue"})
    with pytest.raises(CurveError, match="crosses fact lineage"):
        s8.observe_partial(
            "a", "other_fact", {"shirt": "gray"},
            target_id=target, fields=["shirt"]
        )
    s8.observe_partial(
        "a", "f", {"shirt": "gray"},
        target_id=target, fields=["shirt"]
    )
    visible = s8.view("a")
    assert all(item["id"] != target for item in visible)

    # Stage 10: restore rejects incompatible snapshots.
    s10 = Stage10BaselineNamespace()
    bad = s10.snapshot()
    bad["version"] = 999
    with pytest.raises(CurveError, match="unsupported snapshot"):
        Stage10BaselineNamespace.restore(bad)


def test_burden_curve_final_two_branch_edges():
    # Coverage edge 32 -> 27:
    # nested mapping comparison succeeds, so _subset continues its outer loop.
    assert _subset(
        {"nested": {"x": 1}, "tail": 2},
        {"nested": {"x": 1, "extra": 9}, "tail": 2},
    )

    # Coverage edge 191 -> 190:
    # Stage 5 retry scan sees a nonmatching listener record first,
    # then continues and finds the exact matching delivery.
    s5 = Stage5WholeCorrection()
    source = s5.observe("speaker", "fact_main", {"x": 1})
    s5.observe("listener", "unrelated_fact", {"y": 2})
    delivered = s5.report("speaker", "listener", source)
    assert s5.report("speaker", "listener", source) == delivered
