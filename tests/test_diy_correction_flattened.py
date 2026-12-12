import json
import runpy
from pathlib import Path

import pytest

from research.diy_correction_flattened import DiyCorrectionFlatWorld, DiyCorrectionError
from research.diy_correction_flattened_experiment import build_result, main


def world():
    return DiyCorrectionFlatWorld()


def test_live_shapes_and_cross_lineage_reject():
    w = world()
    old = w.observe("a", "f", {"shirt": "blue"})

    with pytest.raises(DiyCorrectionError):
        w.observe("a", "f", {"shirt": "gray"}, supersedes="bad")
    with pytest.raises(DiyCorrectionError):
        w.observe("a", "f", {"shirt": "gray"}, supersedes=[old, old])
    with pytest.raises(DiyCorrectionError):
        w.observe("a", "f", {"shirt": "gray"}, supersedes_fields=[old])
    with pytest.raises(DiyCorrectionError):
        w.observe("a", "f", {"shirt": "gray"}, supersedes_fields={old: []})
    with pytest.raises(DiyCorrectionError):
        w.observe("a", "f", {"shirt": "gray"}, supersedes_fields={old: ["shirt", "shirt"]})
    with pytest.raises(DiyCorrectionError):
        w.observe(
            "a",
            "f",
            {"shirt": "gray"},
            supersedes=[old],
            supersedes_fields={old: ["shirt"]},
        )

    other = w.observe("a", "other", {"x": 1})
    with pytest.raises(DiyCorrectionError):
        w.observe("a", "f", {"shirt": "gray"}, supersedes=[other])
    with pytest.raises(DiyCorrectionError):
        w.observe("a", "f", {"shirt": "gray"}, supersedes_fields={other: ["x"]})


def test_restore_rejects_whole_graph_corruption():
    w = world()
    old = w.observe("a", "f", {"shirt": "blue"})
    r1 = w.observe("a", "f", {"shirt": "gray"})
    r2 = w.observe("a", "f", {"shirt": "navy"})

    bad = w.snapshot()
    bad["records"][r1]["supersedes"] = "bad"
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    bad = w.snapshot()
    bad["records"][r1]["supersedes"] = [old]
    bad["records"][r2]["supersedes"] = [old]
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    bad = w.snapshot()
    bad["records"][r1]["supersedes"] = [r2]
    bad["records"][r2]["supersedes"] = [r1]
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    bad = w.snapshot()
    bad["records"][r1]["supersedes"] = [r1]
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    bad = w.snapshot()
    bad["records"][r1]["supersedes"] = ["missing"]
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)


def test_restore_rejects_field_graph_corruption():
    w = world()
    old = w.observe("a", "f", {"shirt": "blue", "direction": "west"})
    r1 = w.observe("a", "f", {"shirt": "gray"})
    r2 = w.observe("a", "f", {"shirt": "navy"})

    variants = []

    bad = w.snapshot()
    bad["records"][r1]["supersedes_fields"] = []
    variants.append(bad)

    bad = w.snapshot()
    bad["records"][r1]["supersedes_fields"] = {old: "shirt"}
    variants.append(bad)

    bad = w.snapshot()
    bad["records"][r1]["supersedes_fields"] = {old: []}
    variants.append(bad)

    bad = w.snapshot()
    bad["records"][r1]["supersedes_fields"] = {old: ["shirt", "shirt"]}
    variants.append(bad)

    bad = w.snapshot()
    bad["records"][r1]["supersedes_fields"] = {"missing": ["shirt"]}
    variants.append(bad)

    bad = w.snapshot()
    bad["records"][r1]["supersedes_fields"] = {r1: ["shirt"]}
    variants.append(bad)

    bad = w.snapshot()
    bad["records"][r1]["supersedes_fields"] = {old: ["missing_field"]}
    variants.append(bad)

    bad = w.snapshot()
    bad["records"][r1]["supersedes_fields"] = {old: ["shirt"]}
    bad["records"][r2]["supersedes_fields"] = {old: ["shirt"]}
    variants.append(bad)

    for bad in variants:
        with pytest.raises(DiyCorrectionError):
            type(w).restore(bad)


def test_restore_rejects_actor_fact_and_full_partial_conflicts():
    w = world()
    old = w.observe("a", "f", {"shirt": "blue"})
    other_actor = w.observe("b", "f", {"shirt": "green"})
    other_fact = w.observe("a", "g", {"state": "x"})
    replacement = w.observe("a", "f", {"shirt": "gray"})

    bad = w.snapshot()
    bad["records"][replacement]["supersedes_fields"] = {other_actor: ["shirt"]}
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    bad = w.snapshot()
    bad["records"][replacement]["supersedes_fields"] = {other_fact: ["state"]}
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    bad = w.snapshot()
    bad["records"][replacement]["supersedes"] = [old]
    bad["records"][replacement]["supersedes_fields"] = {old: ["shirt"]}
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    full = w.observe("a", "f", {"shirt": "white"}, supersedes=[old])
    assert full
    partial = w.observe("a", "f", {"direction": "west"})
    bad = w.snapshot()
    bad["records"][partial]["supersedes_fields"] = {old: ["shirt"]}
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)


def test_exact_semantic_payload_required_for_equivalence():
    w = world()
    old = w.observe("a", "f", {"shirt": "blue", "direction": "west"})
    b_old = w.report("a", "b", old)
    gray = w.observe("a", "f", {"shirt": "gray"})
    w.report("a", "b", gray, supersedes_fields={b_old: ["shirt"]})

    expanded = w.observe("a", "f", {"shirt": "gray", "direction": "west"})
    with pytest.raises(DiyCorrectionError):
        w.report(
            "a",
            "b",
            expanded,
            supersedes_fields={b_old: ["shirt"]},
        )


def test_corrupted_semantic_target_cannot_be_reused_as_equivalent():
    w = world()
    old = w.observe("a", "f", {"shirt": "blue"})
    b_old = w.report("a", "b", old)
    gray = w.observe("a", "f", {"shirt": "gray"})
    active = w.report("a", "b", gray, supersedes_fields={b_old: ["shirt"]})
    w.records[active]["equivalent_to"] = b_old

    gray2 = w.observe("a", "f", {"shirt": "gray"})
    with pytest.raises(DiyCorrectionError):
        w.report("a", "b", gray2, supersedes_fields={b_old: ["shirt"]})


def test_valid_equivalent_and_restore_still_work():
    w = world()
    old = w.observe("a", "f", {"shirt": "blue", "direction": "west"})
    b_old = w.report("a", "b", old)
    a_new = w.observe("a", "f", {"shirt": "gray"}, supersedes_fields={old: ["shirt"]})
    c_new = w.report("a", "c", a_new, details={"shirt": "gray"})
    active = w.report("c", "b", c_new, details={"shirt": "gray"}, supersedes_fields={b_old: ["shirt"]})
    late = w.report("a", "b", a_new, details={"shirt": "gray"}, supersedes_fields={b_old: ["shirt"]})

    history = {item["id"]: item for item in w.view("b")}
    assert history[late]["equivalent_to"] == active

    restored = type(w).restore(w.snapshot())
    assert restored.snapshot() == w.snapshot()


def test_snapshot_container_validation_and_equivalent_validation():
    w = world()
    obs = w.observe("a", "f", {"x": 1})

    bad = w.snapshot()
    bad["records"] = []
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    bad = w.snapshot()
    bad["actor_records"] = {"a": "not-list"}
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    bad = w.snapshot()
    bad["records"][obs]["equivalent_to"] = obs
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)


def test_metrics_and_cli(capsys):
    result = build_result()
    assert result["winner"] == "NONE"
    assert result["flattened_diy"]["nonblank_noncomment_lines"] > 0

    main()
    parsed = json.loads(capsys.readouterr().out)
    assert parsed["experiment"] == "diy_correction_flattened_v1"

    path = (
        Path(__file__).resolve().parents[1]
        / "research"
        / "diy_correction_flattened_experiment.py"
    )
    runpy.run_path(str(path), run_name="__main__")
    parsed = json.loads(capsys.readouterr().out)
    assert parsed["winner"] == "NONE"


def test_live_equivalent_marker_validation_is_fail_closed():
    w = world()
    source = w.observe("a", "f", {"x": 1})
    report = w.report("a", "b", source)
    w.records[report]["equivalent_to"] = "missing"
    with pytest.raises(DiyCorrectionError):
        w.view("b")

    w = world()
    source = w.observe("a", "f", {"x": 1})
    r1 = w.report("a", "b", source)
    source2 = w.observe("a", "f", {"x": 1})
    r2 = w.report("a", "b", source2)
    w.records[r1]["equivalent_to"] = r2
    w.records[r2]["equivalent_to"] = r1
    with pytest.raises(DiyCorrectionError):
        w.view("b")

    w = world()
    source = w.observe("a", "f", {"x": 1})
    r1 = w.report("a", "b", source)
    source2 = w.observe("a", "g", {"x": 1})
    r2 = w.report("a", "b", source2)
    w.records[r2]["equivalent_to"] = r1
    with pytest.raises(DiyCorrectionError):
        w.view("b")

    w = world()
    source = w.observe("a", "f", {"x": 1})
    r1 = w.report("a", "b", source)
    source2 = w.observe("a", "f", {"x": 2})
    r2 = w.report("a", "b", source2)
    w.records[r2]["equivalent_to"] = r1
    with pytest.raises(DiyCorrectionError):
        w.view("b")


def test_remaining_integrity_coverage_paths():
    # Internal duplicate whole target.
    w = world()
    old = w.observe("a", "f", {"x": 1})
    replacement = w.observe("a", "f", {"x": 2})
    w.records[replacement]["supersedes"] = [old, old]
    with pytest.raises(DiyCorrectionError):
        w._whole_index("a")

    # Corrupt whole edge across actor boundary.
    w = world()
    foreign = w.observe("b", "f", {"x": 1})
    local = w.observe("a", "f", {"x": 2})
    w.records[local]["supersedes"] = [foreign]
    with pytest.raises(DiyCorrectionError):
        w._whole_index("a")

    # Corrupt whole edge across fact lineage.
    w = world()
    other_fact = w.observe("a", "g", {"x": 1})
    local = w.observe("a", "f", {"x": 2})
    w.records[local]["supersedes"] = [other_fact]
    with pytest.raises(DiyCorrectionError):
        w._whole_index("a")

    # DFS branch where a valid target exists in records but is not itself
    # present in the actor-record index.
    w = world()
    orphan = w.observe("a", "f", {"x": 1})
    local = w.observe("a", "f", {"x": 2})
    w.records[local]["supersedes"] = [orphan]
    w.actor_records["a"].remove(orphan)
    assert w._whole_index("a") == {orphan: local}

    # Whole target was already superseded.
    w = world()
    old = w.observe("a", "f", {"x": 1})
    w.observe("a", "f", {"x": 2}, supersedes=[old])
    with pytest.raises(DiyCorrectionError):
        w.observe("a", "f", {"x": 3}, supersedes=[old])

    # Field target was already fully superseded.
    w = world()
    old = w.observe("a", "f", {"x": 1, "y": 2})
    w.observe("a", "f", {"x": 2, "y": 2}, supersedes=[old])
    with pytest.raises(DiyCorrectionError):
        w.observe("a", "f", {"y": 3}, supersedes_fields={old: ["y"]})

    # Requested field does not exist on the target.
    w = world()
    old = w.observe("a", "f", {"x": 1})
    with pytest.raises(DiyCorrectionError):
        w.observe("a", "f", {"missing": 2}, supersedes_fields={old: ["missing"]})

    # Report provenance cycle.
    w = world()
    source = w.observe("a", "f", {"x": 1})
    to_b = w.report("a", "b", source)
    with pytest.raises(DiyCorrectionError):
        w.report("b", "a", to_b)

    # Report attempts to invent information not present in the source.
    w = world()
    source = w.observe("a", "f", {"shirt": "blue"})
    with pytest.raises(DiyCorrectionError):
        w.report("a", "b", source, details={"shirt": "navy"})

    # Exact report retry is idempotent.
    w = world()
    source = w.observe("a", "f", {"x": 1})
    first = w.report("a", "b", source)
    second = w.report("a", "b", source)
    assert second == first

    # Existing semantic replacement differs in value, so equivalence must
    # reject and normal validation must fail on the already-superseded field.
    w = world()
    old = w.observe("a", "f", {"shirt": "blue"})
    b_old = w.report("a", "b", old)
    gray = w.observe("a", "f", {"shirt": "gray"})
    w.report(
        "a",
        "b",
        gray,
        supersedes_fields={b_old: ["shirt"]},
    )
    navy = w.observe("a", "f", {"shirt": "navy"})
    with pytest.raises(DiyCorrectionError):
        w.report(
            "a",
            "b",
            navy,
            supersedes_fields={b_old: ["shirt"]},
        )

    # Unsupported snapshot version.
    w = world()
    bad = w.snapshot()
    bad["version"] = 999
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    # Reach actor-record container validation with a JSON-valid non-list.
    # _copy() canonicalizes tuples to lists, so use a string and arrange the
    # record key such that the earlier indexed-record equality gate still
    # passes before the explicit list-type check runs.
    w = world()
    rid = w.observe("a", "f", {"x": 1})
    bad = w.snapshot()
    record = bad["records"].pop(rid)
    record["id"] = "r"
    bad["records"]["r"] = record
    bad["actor_records"] = {"a": "r"}
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    # Restore actor mismatch after graph validation succeeds.
    w = world()
    rid = w.observe("a", "f", {"x": 1})
    bad = w.snapshot()
    bad["records"][rid]["actor"] = "b"
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)


def test_flattened_remaining_helper_and_restore_coverage():
    from research.diy_correction_flattened import _copy, _subset

    # Strict-JSON helper failure path.
    with pytest.raises(DiyCorrectionError):
        _copy({"bad": {1, 2, 3}})
    with pytest.raises(DiyCorrectionError):
        _copy({"bad": float("nan")})

    # _subset false branches: missing key, nested source not a mapping,
    # nested recursive mismatch, and scalar mismatch.
    assert not _subset({"missing": 1}, {"x": 1})
    assert not _subset({"x": {"y": 1}}, {"x": 1})
    assert not _subset({"x": {"y": 2}}, {"x": {"y": 1}})
    assert not _subset({"x": 2}, {"x": 1})

    # Ownership mismatch.
    w = world()
    source = w.observe("a", "f", {"x": 1})
    with pytest.raises(DiyCorrectionError):
        w.report("b", "c", source)

    # A record whose every field has been superseded becomes non-current.
    w = world()
    old = w.observe("a", "f", {"shirt": "blue"})
    w.observe(
        "a",
        "f",
        {"shirt": "gray"},
        supersedes_fields={old: ["shirt"]},
    )
    history = {item["id"]: item for item in w.view("a")}
    assert history[old]["current"] is False
    assert history[old]["current_details"] == {}
    assert all(item["id"] != old for item in w.view("a", current_only=True))

    # Restore: non-mapping record container.
    w = world()
    w.observe("a", "f", {"x": 1})
    bad = w.snapshot()
    bad["records"] = []
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    # Restore: non-mapping actor-record container.
    bad = w.snapshot()
    bad["actor_records"] = []
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    # Restore: actor-record index does not match records.
    bad = w.snapshot()
    bad["actor_records"] = {}
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)

    # Restore: actor record points at a record with the wrong owner.
    bad = w.snapshot()
    rid = next(iter(bad["records"]))
    bad["records"][rid]["actor"] = "other"
    with pytest.raises(DiyCorrectionError):
        type(w).restore(bad)


def test_flattened_final_two_coverage_edges():
    from research.diy_correction_flattened import _subset

    # Cover nested-subset success followed by another outer-loop item.
    assert _subset(
        {"nested": {"x": 1}, "tail": 2},
        {"nested": {"x": 1}, "tail": 2, "extra": 3},
    )

    # Exercise a multi-field equivalence scan where one field is already
    # semantically replaced but a later field is not. This forces the scan
    # through its partial-match / break path before normal fail-closed
    # correction validation rejects the already-superseded field.
    w = world()
    original = w.observe(
        "a",
        "f",
        {"shirt": "blue", "direction": "west"},
    )
    b_original = w.report("a", "b", original)

    gray = w.observe("a", "f", {"shirt": "gray"})
    w.report(
        "a",
        "b",
        gray,
        supersedes_fields={b_original: ["shirt"]},
    )

    mixed = w.observe(
        "a",
        "f",
        {"shirt": "gray", "direction": "west"},
    )
    with pytest.raises(DiyCorrectionError):
        w.report(
            "a",
            "b",
            mixed,
            supersedes_fields={b_original: ["shirt", "direction"]},
        )


@pytest.mark.parametrize(
    ("actor", "fact_id", "details"),
    [
        ("", "f", {"x": 1}),
        ("a", "", {"x": 1}),
        ("a", "f", {}),
    ],
)
def test_flattened_rejects_missing_actor_fact_or_details(actor, fact_id, details):
    w = world()
    with pytest.raises(DiyCorrectionError):
        w.observe(actor, fact_id, details)
