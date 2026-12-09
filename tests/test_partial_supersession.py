import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from tests.helpers import (
    make_world,
    _base_snapshot_with_report,
    _field_restore_fixture,
    _out_of_order_correction_world,
)


def test_partial_supersession_keeps_unrelated_fields_current():
    w = make_world()
    source = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    old = w.report("a", "police", source)
    correction = w.observe(
        "police",
        "f1",
        details={"shirt_color": "gray"},
        supersedes_fields={old: ["shirt_color"]},
    )
    history = {item["id"]: item for item in w.view("police", include_status=True).items}
    assert history[old]["details"] == {"shirt_color": "blue", "direction": "west"}
    assert history[old]["superseded_fields"] == {"shirt_color": correction}
    assert history[old]["current_details"] == {"direction": "west"}
    current = w.view("police", current_only=True, include_status=True).items
    assert current[0]["id"] == old
    assert current[0]["details"] == {"direction": "west"}
    assert current[1]["id"] == correction
    assert current[1]["details"] == {"shirt_color": "gray"}

def test_conflict_without_partial_supersession_still_coexists():
    w = make_world()
    src = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    old = w.report("a", "police", src)
    newer = w.observe("police", "f1", details={"shirt_color": "gray"})
    current = {item["id"]: item for item in w.view("police", current_only=True).items}
    assert current[old]["details"] == {"shirt_color": "blue", "direction": "west"}
    assert current[newer]["details"] == {"shirt_color": "gray"}

def test_partial_supersession_can_remove_last_remaining_field():
    w = make_world()
    src = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    old = w.report("a", "police", src)
    c1 = w.observe("police", "f1", details={"shirt_color": "gray"}, supersedes_fields={old: ["shirt_color"]})
    c2 = w.observe("police", "f1", details={"direction": "east"}, supersedes_fields={old: ["direction"]})
    ids = [item["id"] for item in w.view("police", current_only=True).items]
    assert old not in ids
    assert ids == [c1, c2]

def test_partial_supersession_rejects_bad_targets_and_duplicate_field_replacement():
    w = make_world()
    src = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    old = w.report("a", "police", src)
    with pytest.raises(KnowledgeError, match="mapping"):
        w.observe("police", "f1", details={"shirt_color": "gray"}, supersedes_fields=[old])
    with pytest.raises(KnowledgeError, match="non-empty lists"):
        w.observe("police", "f1", details={"shirt_color": "gray"}, supersedes_fields={old: []})
    with pytest.raises(KnowledgeError, match="duplicate field"):
        w.observe("police", "f1", details={"shirt_color": "gray"}, supersedes_fields={old: ["shirt_color", "shirt_color"]})
    with pytest.raises(KnowledgeError, match="unknown"):
        w.observe("police", "f1", details={"shirt_color": "gray"}, supersedes_fields={"rep_999999": ["shirt_color"]})
    with pytest.raises(KnowledgeError, match="do not possess"):
        w.observe("a", "f1", details={"shirt_color": "gray"}, supersedes_fields={old: ["shirt_color"]})
    with pytest.raises(KnowledgeError, match="does not exist"):
        w.observe("police", "f1", details={"shirt_color": "gray"}, supersedes_fields={old: ["height"]})
    c = w.observe("police", "f1", details={"shirt_color": "gray"}, supersedes_fields={old: ["shirt_color"]})
    assert c
    with pytest.raises(KnowledgeError, match="already superseded"):
        w.observe("police", "f1", details={"shirt_color": "navy"}, supersedes_fields={old: ["shirt_color"]})

def test_partial_supersession_survives_snapshot_restore_and_migrates_v2():
    w = make_world()
    src = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    old = w.report("a", "police", src)
    w.observe("police", "f1", details={"shirt_color": "gray"}, supersedes_fields={old: ["shirt_color"]})
    restored = KnowledgeWorld.restore(w.snapshot())
    assert restored.snapshot() == w.snapshot()
    assert restored.view("police", current_only=True).items == w.view("police", current_only=True).items

    legacy = w.snapshot()
    legacy["snapshot_version"] = 2
    for record in legacy["records"].values():
        record.pop("supersedes_fields")
    migrated = KnowledgeWorld.restore(legacy)
    assert migrated.snapshot()["snapshot_version"] == 4
    assert all(record["supersedes_fields"] == {} for record in migrated.snapshot()["records"].values())

def test_restore_rejects_malformed_field_supersession_graph():
    w = make_world()
    src = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    old = w.report("a", "police", src)
    correction = w.observe("police", "f1", details={"shirt_color": "gray"}, supersedes_fields={old: ["shirt_color"]})

    bad = w.snapshot()
    bad["records"][correction]["supersedes_fields"] = {old: "shirt_color"}
    with pytest.raises(KnowledgeError, match="non-empty lists"):
        KnowledgeWorld.restore(bad)

    bad = w.snapshot()
    bad["records"][correction]["supersedes_fields"] = {old: ["missing"]}
    with pytest.raises(KnowledgeError, match="missing from target"):
        KnowledgeWorld.restore(bad)

    bad = w.snapshot()
    bad["records"][correction]["supersedes_fields"] = {old: ["shirt_color", "shirt_color"]}
    with pytest.raises(KnowledgeError, match="duplicate field"):
        KnowledgeWorld.restore(bad)

def test_live_field_supersession_index_fails_closed_on_duplicate_internal_corruption():
    w = make_world()
    old = w.observe("a", "f1", details={"shirt": "blue"})
    r1 = w.observe("a", "f1", details={"shirt": "gray"})
    r2 = w.observe("a", "f1", details={"shirt": "navy"})
    w._records[r1]["supersedes_fields"] = {old: ["shirt"]}
    w._records[r2]["supersedes_fields"] = {old: ["shirt"]}
    with pytest.raises(KnowledgeError, match="field is superseded more than once"):
        w.view("a")

def test_live_partial_supersession_rejects_cross_fact_and_fully_superseded_target():
    w = make_world()
    old = w.observe("a", "f1", details={"shirt": "blue"})
    w.fact("f2", subject="other", predicate="state", value="x")
    with pytest.raises(KnowledgeError, match="one fact lineage"):
        w.observe("a", "f2", details={"state": "y"}, supersedes_fields={old: ["shirt"]})
    replacement = w.observe("a", "f1", details={"shirt": "gray"}, supersedes=[old])
    assert replacement
    with pytest.raises(KnowledgeError, match="already superseded"):
        w.observe("a", "f1", details={"shirt": "navy"}, supersedes_fields={old: ["shirt"]})

def test_restore_rejects_nonmapping_field_supersession_container():
    w = make_world()
    old = w.observe("a", "f1", details={"shirt": "blue"})
    bad = w.snapshot()
    bad["records"][old]["supersedes_fields"] = []
    with pytest.raises(KnowledgeError, match="must be a mapping"):
        KnowledgeWorld.restore(bad)

def test_restore_rejects_missing_field_supersession_target():
    w, old, replacement = _field_restore_fixture()
    bad = w.snapshot()
    bad["records"][replacement]["supersedes_fields"] = {"obs_999999": ["shirt"]}
    with pytest.raises(KnowledgeError, match="missing record"):
        KnowledgeWorld.restore(bad)

def test_restore_rejects_field_supersession_actor_mismatch():
    w, old, replacement = _field_restore_fixture()
    other = w.observe("b", "f1", details={"shirt": "blue"})
    bad = w.snapshot()
    bad["records"][replacement]["supersedes_fields"] = {other: ["shirt"]}
    with pytest.raises(KnowledgeError, match="actor mismatch"):
        KnowledgeWorld.restore(bad)

def test_restore_rejects_field_supersession_fact_mismatch():
    w, old, replacement = _field_restore_fixture()
    w.fact("f2", subject="other", predicate="state", value="x")
    other = w.observe("a", "f2", details={"state": "x"})
    bad = w.snapshot()
    bad["records"][replacement]["supersedes_fields"] = {other: ["state"]}
    with pytest.raises(KnowledgeError, match="fact lineage mismatch"):
        KnowledgeWorld.restore(bad)

def test_restore_rejects_partial_self_supersession():
    w, old, replacement = _field_restore_fixture()
    bad = w.snapshot()
    bad["records"][replacement]["supersedes_fields"] = {replacement: ["shirt"]}
    with pytest.raises(KnowledgeError, match="partially supersede itself"):
        KnowledgeWorld.restore(bad)

def test_restore_rejects_partial_supersession_of_fully_superseded_record():
    w = make_world()
    old = w.observe("a", "f1", details={"shirt": "blue"})
    full = w.observe("a", "f1", details={"shirt": "gray"}, supersedes=[old])
    partial = w.observe("a", "f1", details={"direction": "west"})
    bad = w.snapshot()
    bad["records"][partial]["supersedes_fields"] = {old: ["shirt"]}
    with pytest.raises(KnowledgeError, match="fully superseded"):
        KnowledgeWorld.restore(bad)

def test_restore_rejects_duplicate_partial_replacement_of_same_field():
    w, old, replacement = _field_restore_fixture()
    second = w.observe("a", "f1", details={"shirt": "navy"})
    bad = w.snapshot()
    bad["records"][second]["supersedes_fields"] = {old: ["shirt"]}
    with pytest.raises(KnowledgeError, match="field is superseded more than once"):
        KnowledgeWorld.restore(bad)
