import json
import math

import pytest

from research.diy_competitor import DiyError, DiyKnowledgeStore, _json_copy, _subset
from research.diy_competitor_experiment import build_result


def test_json_copy_and_invalid_values():
    value = {"a": [1, True, None, {"b": "x"}]}
    assert _json_copy(value) == value
    with pytest.raises(DiyError, match="strict JSON"):
        _json_copy({"bad": {1, 2}})
    with pytest.raises(DiyError, match="strict JSON"):
        _json_copy({"bad": math.nan})


def test_subset_recursive_paths():
    source = {"a": 1, "nested": {"b": 2}}
    assert _subset({"a": 1}, source)
    assert _subset({"nested": {"b": 2}}, source)
    assert not _subset({"missing": 1}, source)
    assert not _subset({"a": 2}, source)
    assert not _subset({"nested": {"b": 3}}, source)
    assert not _subset({"nested": {"b": 2}}, {"nested": 7})


def test_baseline_is_separate_from_acquired():
    store = DiyKnowledgeStore()
    store.seed_baseline("guard", {"role": "guard"})
    store.seed_baseline("guard", {"law_known": True})
    record = store.observe("guard", "f1", {"shirt": "gray"})
    view = store.view("guard")
    assert view["baseline"] == {"role": "guard", "law_known": True}
    assert view["acquired"][0]["record_id"] == record
    with pytest.raises(DiyError, match="actor required"):
        store.seed_baseline("", {})


def test_observe_validation_and_view_unknown_actor():
    store = DiyKnowledgeStore()
    with pytest.raises(DiyError, match="actor and fact_id"):
        store.observe("", "f1", {"x": 1})
    with pytest.raises(DiyError, match="actor and fact_id"):
        store.observe("a", "", {"x": 1})
    with pytest.raises(DiyError, match="details required"):
        store.observe("a", "f1", {})
    assert store.view("nobody") == {"actor": "nobody", "baseline": {}, "acquired": []}


def test_report_subset_provenance_idempotence_and_cycle():
    store = DiyKnowledgeStore()
    source = store.observe("a", "f1", {"shirt": "gray", "face": True})
    report = store.report("a", "b", source, {"shirt": "gray"})
    assert store.report("a", "b", source, {"shirt": "gray"}) == report
    assert store.view("b")["acquired"][0]["provenance"] == ["a", "b"]
    with pytest.raises(DiyError, match="unknown source"):
        store.report("a", "b", "missing")
    with pytest.raises(DiyError, match="speaker does not own"):
        store.report("x", "b", source)
    with pytest.raises(DiyError, match="invents information"):
        store.report("a", "c", source, {"vehicle": "red"})
    with pytest.raises(DiyError, match="invents information"):
        store.report("a", "c", source, {})
    with pytest.raises(DiyError, match="provenance cycle"):
        store.report("b", "a", report)


def test_report_default_payload():
    store = DiyKnowledgeStore()
    source = store.observe("a", "f1", {"x": 1})
    report = store.report("a", "b", source)
    assert store.view("b")["acquired"][0]["details"] == {"x": 1}
    assert report.startswith("r")


def test_whole_record_correction_and_downstream_isolation():
    store = DiyKnowledgeStore()
    old = store.observe("a", "f1", {"shirt": "blue"})
    downstream = store.report("a", "b", old)
    replacement = store.observe("a", "f1", {"shirt": "gray"}, supersedes=old)
    assert store.view("a")["acquired"][0]["details"] == {"shirt": "gray"}
    assert store.view("b")["acquired"][0]["details"] == {"shirt": "blue"}
    new_downstream = store.report("a", "b", replacement, supersedes=downstream)
    assert store.view("b")["acquired"][0]["record_id"] == new_downstream
    assert store.view("b")["acquired"][0]["details"] == {"shirt": "gray"}
    with pytest.raises(DiyError, match="already superseded"):
        store.observe("a", "f1", {"shirt": "black"}, supersedes=old)


def test_invalid_supersession_targets():
    store = DiyKnowledgeStore()
    old = store.observe("a", "f1", {"x": 1})
    with pytest.raises(DiyError, match="unknown superseded"):
        store.observe("a", "f1", {"x": 2}, supersedes="missing")
    with pytest.raises(DiyError, match="invalid supersession"):
        store.observe("b", "f1", {"x": 2}, supersedes=old)
    with pytest.raises(DiyError, match="invalid supersession"):
        store.observe("a", "f2", {"x": 2}, supersedes=old)


def test_snapshot_restore_exact_and_validation():
    store = DiyKnowledgeStore()
    store.seed_baseline("a", {"role": "guard"})
    source = store.observe("a", "f1", {"x": 1})
    store.report("a", "b", source)
    snap = store.snapshot()
    restored = DiyKnowledgeStore.restore(snap)
    assert restored.snapshot() == snap
    wrong = dict(snap)
    wrong["version"] = 999
    with pytest.raises(DiyError, match="unsupported snapshot"):
        DiyKnowledgeStore.restore(wrong)
    corrupt = json.loads(json.dumps(snap))
    corrupt["actor_records"]["a"] = []
    with pytest.raises(DiyError, match="corrupt record index"):
        DiyKnowledgeStore.restore(corrupt)


def test_experiment_is_non_rigged_and_records_gap():
    result = build_result()
    assert result["scoring"].startswith("NO_AGGREGATE_WINNER")
    capabilities = {row["capability"]: row for row in result["capabilities"]}
    assert capabilities["partial_field_correction"] == {
        "capability": "partial_field_correction", "diy": False, "ghost": True
    }
    assert capabilities["baseline_vs_acquired_namespace"] == {
        "capability": "baseline_vs_acquired_namespace", "diy": True, "ghost": False
    }
    assert result["shared_scenario"]["diy"]["snapshot_restore_exact"] is True
    assert result["shared_scenario"]["ghost"]["baseline_namespace"] == "NOT_PRESENT_AS_PUBLIC_CORE_OPERATION"


def test_public_method_and_metric_output_is_stable_enough_for_audit():
    result = build_result()
    assert "seed_baseline" in result["code_metrics"]["diy"]["public_methods"]
    assert "observe" in result["code_metrics"]["diy"]["public_methods"]
    assert "report" in result["code_metrics"]["diy"]["public_methods"]
    assert "view" in result["code_metrics"]["diy"]["public_methods"]
    assert result["code_metrics"]["diy"]["nonblank_noncomment_lines"] > 0
    assert result["code_metrics"]["ghost"]["nonblank_noncomment_lines"] > 0


def test_experiment_main_and_direct_execution_paths(capsys):
    import runpy
    from pathlib import Path
    from research import diy_competitor_experiment as experiment

    experiment.main()
    direct = capsys.readouterr().out
    parsed = json.loads(direct)
    assert parsed["experiment"] == "diy_competitor_audit_v1"

    module_path = (
        Path(__file__).resolve().parents[1]
        / "research"
        / "diy_competitor_experiment.py"
    )
    runpy.run_path(str(module_path), run_name="__main__")
    direct_main = capsys.readouterr().out
    parsed_main = json.loads(direct_main)
    assert parsed_main["experiment"] == "diy_competitor_audit_v1"
