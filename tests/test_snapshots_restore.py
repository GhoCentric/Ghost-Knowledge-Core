import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from tests.helpers import (
    make_world,
    _base_snapshot_with_report,
    _field_restore_fixture,
    _out_of_order_correction_world,
)


def test_snapshot_restore_exact_and_counters_continue():
    w = make_world()
    obs = w.observe("guard_a", "f1", details={"suspect": "red_jacket"})
    w.report("guard_a", "guard_b", obs)
    snap = w.snapshot()
    restored = KnowledgeWorld.restore(snap)
    assert restored.snapshot() == snap
    assert restored.view("guard_b").as_dict() == w.view("guard_b").as_dict()
    next_obs = restored.observe("guard_c", "f1", details={"sound": "alarm"})
    assert next_obs == "obs_000002"

def test_snapshot_is_copy_not_live_state():
    w = make_world()
    snap = w.snapshot()
    snap["facts"]["f1"]["value"] = "tampered"
    assert w.truth("f1")["value"] == "player"

def test_restore_rejects_tampered_report_that_invents_information():
    w = make_world()
    obs = w.observe("guard_a", "f1", details={"suspect": "red_jacket"})
    rep = w.report("guard_a", "guard_b", obs)
    snap = w.snapshot()
    snap["records"][rep]["details"] = {"suspect": "player"}
    with pytest.raises(KnowledgeError, match="unavailable"):
        KnowledgeWorld.restore(snap)

@pytest.mark.parametrize(
    "mutator, message",
    [
        (lambda s: "not-a-map", "snapshot must be a mapping"),
        (lambda s: {k: v for k, v in s.items() if k != "facts"}, "snapshot keys"),
        (lambda s: {**s, "snapshot_version": 999}, "unsupported snapshot version"),
        (lambda s: {**s, "facts": []}, "facts must be a mapping"),
        (lambda s: {**s, "records": []}, "records must be a mapping"),
        (lambda s: {**s, "actor_records": []}, "actor_records must be a mapping"),
        (lambda s: {**s, "obs_counter": -1}, "invalid obs_counter"),
        (lambda s: {**s, "obs_counter": "1"}, "invalid obs_counter"),
        (lambda s: {**s, "report_counter": -1}, "invalid report_counter"),
        (lambda s: {**s, "report_counter": "1"}, "invalid report_counter"),
    ],
)
def test_restore_top_level_validation(mutator, message):
    snap = _base_snapshot_with_report()
    candidate = mutator(snap)
    with pytest.raises(KnowledgeError, match=message):
        KnowledgeWorld.restore(candidate)

def test_restore_actor_record_validation_paths():
    snap = _base_snapshot_with_report()

    s = json.loads(json.dumps(snap))
    s["actor_records"]["a"] = "bad"
    with pytest.raises(KnowledgeError, match="record list"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(snap))
    s["actor_records"]["a"] = ["missing"]
    with pytest.raises(KnowledgeError, match="missing record"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(snap))
    s["records"][s["actor_records"]["a"][0]]["actor"] = "other"
    with pytest.raises(KnowledgeError, match="actor mismatch"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(snap))
    s["actor_records"][""] = []
    with pytest.raises(KnowledgeError, match="snapshot actor"):
        KnowledgeWorld.restore(s)

def test_restore_record_validation_paths():
    snap = _base_snapshot_with_report()
    obs_id = snap["actor_records"]["a"][0]
    rep_id = snap["actor_records"]["b"][0]

    s = json.loads(json.dumps(snap))
    s["records"][obs_id]["extra"] = 1
    with pytest.raises(KnowledgeError, match="record shape"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(snap))
    s["records"][obs_id]["kind"] = "weird"
    with pytest.raises(KnowledgeError, match="record kind"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(snap))
    s["records"][obs_id]["fact_ref"] = "missing"
    with pytest.raises(KnowledgeError, match="missing fact"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(snap))
    s["records"][obs_id]["details"] = {}
    with pytest.raises(KnowledgeError, match="details"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(snap))
    s["records"][obs_id]["details"] = []
    with pytest.raises(KnowledgeError, match="details"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(snap))
    s["records"][obs_id]["source_record"] = rep_id
    with pytest.raises(KnowledgeError, match="observation cannot"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(snap))
    s["records"][rep_id]["source_record"] = "missing"
    with pytest.raises(KnowledgeError, match="report references missing source"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(snap))
    s["records"][rep_id]["source_actor"] = "wrong"
    with pytest.raises(KnowledgeError, match="source actor mismatch"):
        KnowledgeWorld.restore(s)

def test_snapshot_survives_strict_json_roundtrip_exactly():
    world = KnowledgeWorld()
    world.fact(
        "f",
        subject="player",
        predicate="profile",
        value={"speed": 1.25, "tags": ["a", "b"], "active": True, "note": None},
        metadata={"zone": "east"},
    )
    obs = world.observe("a", "f", details={"color": "blue", "scores": [1, 2, 3]})
    world.report("a", "b", obs)
    encoded = json.dumps(world.snapshot(), allow_nan=False, sort_keys=True)
    decoded = json.loads(encoded)
    restored = KnowledgeWorld.restore(decoded)
    assert restored.snapshot() == world.snapshot()

@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf"), {1: "bad"}, ("tuple",)])
def test_fact_rejects_values_that_are_not_strict_json_safe(bad):
    world = KnowledgeWorld()
    with pytest.raises(KnowledgeError, match="JSON-safe|non-finite|non-string"):
        world.fact("f", subject="x", predicate="y", value=bad)

@pytest.mark.parametrize("bad_details", [{"x": float("nan")}, {"x": {1: "bad"}}, {"x": {1, 2}}])
def test_observation_rejects_non_json_safe_details(bad_details):
    world = KnowledgeWorld()
    world.fact("f", subject="x", predicate="y", value=1)
    with pytest.raises(KnowledgeError, match="JSON-safe|non-finite|non-string"):
        world.observe("a", "f", details=bad_details)

def test_restore_rejects_duplicate_record_in_actor_index():
    snap = _base_snapshot_with_report()
    rid = snap["actor_records"]["a"][0]
    snap["actor_records"]["a"].append(rid)
    with pytest.raises(KnowledgeError, match="duplicate record"):
        KnowledgeWorld.restore(snap)

def test_restore_rejects_orphan_record_not_in_actor_index():
    snap = _base_snapshot_with_report()
    rid = snap["actor_records"]["b"].pop()
    assert rid in snap["records"]
    with pytest.raises(KnowledgeError, match="exactly once"):
        KnowledgeWorld.restore(snap)

def test_restore_rejects_counter_rollback_that_could_overwrite_record():
    snap = _base_snapshot_with_report()
    snap["obs_counter"] = 0
    with pytest.raises(KnowledgeError, match="obs_counter does not match"):
        KnowledgeWorld.restore(snap)
    snap = _base_snapshot_with_report()
    snap["report_counter"] = 0
    with pytest.raises(KnowledgeError, match="report_counter does not match"):
        KnowledgeWorld.restore(snap)

def test_restore_rejects_report_fact_lineage_tamper():
    world = KnowledgeWorld()
    world.fact("f1", subject="x", predicate="y", value=1)
    world.fact("f2", subject="x", predicate="y", value=2)
    obs = world.observe("a", "f1", details={"x": 1})
    rep = world.report("a", "b", obs)
    snap = world.snapshot()
    snap["records"][rep]["fact_ref"] = "f2"
    with pytest.raises(KnowledgeError, match="fact lineage"):
        KnowledgeWorld.restore(snap)

def test_restore_rejects_record_id_kind_mismatch():
    snap = _base_snapshot_with_report()
    obs = snap["actor_records"]["a"][0]
    snap["records"][obs]["kind"] = "report"
    snap["records"][obs]["source_record"] = snap["actor_records"]["b"][0]
    snap["records"][obs]["source_actor"] = "b"
    with pytest.raises(KnowledgeError, match="record id does not match"):
        KnowledgeWorld.restore(snap)

def test_restore_rejects_malformed_fact_payload_and_ids():
    snap = _base_snapshot_with_report()
    snap["facts"]["f1"]["extra"] = True
    with pytest.raises(KnowledgeError, match="fact shape"):
        KnowledgeWorld.restore(snap)

    snap = _base_snapshot_with_report()
    snap["facts"]["f1"]["subject"] = ""
    with pytest.raises(KnowledgeError, match="fact subject"):
        KnowledgeWorld.restore(snap)

    snap = _base_snapshot_with_report()
    snap["facts"]["f1"]["predicate"] = ""
    with pytest.raises(KnowledgeError, match="fact predicate"):
        KnowledgeWorld.restore(snap)

    snap = _base_snapshot_with_report()
    snap["facts"]["f1"]["metadata"] = []
    with pytest.raises(KnowledgeError, match="metadata must be a mapping"):
        KnowledgeWorld.restore(snap)

def test_restore_rejects_non_mapping_fact_entry():
    snap = _base_snapshot_with_report()
    snap["facts"]["f1"] = ["bad"]
    with pytest.raises(KnowledgeError, match="fact must be a mapping"):
        KnowledgeWorld.restore(snap)

def test_restore_mid_chain_still_blocks_return_to_pre_restore_actor():
    world = KnowledgeWorld()
    world.fact("f", subject="player", predicate="seen", value="vault")
    obs = world.observe("a", "f", details={"shirt": "blue"})
    rep_b = world.report("a", "b", obs)
    restored = KnowledgeWorld.restore(world.snapshot())
    rep_c = restored.report("b", "c", rep_b)
    with pytest.raises(KnowledgeError, match="provenance cycle"):
        restored.report("c", "a", rep_c)

def test_supersession_survives_snapshot_restore_exactly():
    w = make_world()
    oa = w.observe("a", "f1", details={"shirt": "blue"})
    old = w.report("a", "police", oa)
    new = w.observe("police", "f1", details={"shirt": "gray"}, supersedes=[old])
    restored = KnowledgeWorld.restore(w.snapshot())
    assert restored.snapshot() == w.snapshot()
    items = {item["id"]: item for item in restored.view("police", include_status=True).items}
    assert items[old]["superseded_by"] == new
    assert items[new]["current"] is True

def test_restore_rejects_bad_supersession_graph_shapes():
    w = make_world()
    oa = w.observe("a", "f1", details={"shirt": "blue"})
    old = w.report("a", "police", oa)
    replacement = w.observe("police", "f1", details={"shirt": "gray"}, supersedes=[old])

    bad = w.snapshot()
    bad["records"][replacement]["supersedes"] = ["rep_999999"]
    with pytest.raises(KnowledgeError, match="missing record"):
        KnowledgeWorld.restore(bad)

    bad = w.snapshot()
    bad["records"][replacement]["supersedes"] = [oa]
    with pytest.raises(KnowledgeError, match="actor mismatch"):
        KnowledgeWorld.restore(bad)

    w2 = make_world()
    o2 = w2.observe("a", "f1", details={"shirt": "blue"})
    r2 = w2.report("a", "police", o2)
    w2.fact("f2", subject="other", predicate="state", value="x")
    n2 = w2.observe("police", "f2", details={"state": "y"})
    bad = w2.snapshot()
    bad["records"][n2]["supersedes"] = [r2]
    with pytest.raises(KnowledgeError, match="fact lineage mismatch"):
        KnowledgeWorld.restore(bad)

def test_restore_migrates_empty_v1_snapshot():
    w = KnowledgeWorld()
    snap = w.snapshot()
    snap["snapshot_version"] = 1
    restored = KnowledgeWorld.restore(snap)
    assert restored.snapshot()["snapshot_version"] == 4

def test_restore_rejects_nonmapping_v2_record_cleanly():
    w = make_world()
    obs = w.observe("a", "f1", details={"shirt": "blue"})
    bad = w.snapshot()
    bad["records"][obs] = "not-a-record"
    with pytest.raises(KnowledgeError, match="record must be a mapping"):
        KnowledgeWorld.restore(bad)

def test_restore_rejects_same_target_full_and_partial_in_one_record():
    w, old, replacement = _field_restore_fixture()
    bad = w.snapshot()
    bad["records"][replacement]["supersedes"] = [old]
    with pytest.raises(KnowledgeError, match="both fully and partially"):
        KnowledgeWorld.restore(bad)
