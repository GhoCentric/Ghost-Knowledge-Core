import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from tests.helpers import (
    make_world,
    _base_snapshot_with_report,
    _field_restore_fixture,
    _out_of_order_correction_world,
)


def test_view_without_provenance_and_bad_actor():
    w = make_world()
    obs = w.observe("a", "f1", details={"x": 1})
    item = w.view("a", include_provenance=False).as_dict()["items"][0]
    assert item == {"id": obs, "kind": "observation", "details": {"x": 1}}
    with pytest.raises(KnowledgeError, match="actor"):
        w.view("")

def test_independent_observation_and_relay_are_provenance_distinguishable():
    world = KnowledgeWorld()
    world.fact("theft_001", subject="item_17", predicate="stolen_by", value="player")
    obs_a = world.observe("npc_a", "theft_001", details={"suspect": "red_jacket"})
    obs_b = world.observe("npc_b", "theft_001", details={"suspect": "red_jacket"})
    relay_to_b = world.report("npc_a", "npc_b", obs_a)
    relay_to_police = world.report("npc_b", "police", relay_to_b)
    direct_to_police = world.report("npc_b", "police", obs_b)

    items = {item["id"]: item for item in world.view("police").as_dict()["items"]}
    assert items[relay_to_police]["source_record"] == relay_to_b
    assert items[direct_to_police]["source_record"] == obs_b

def test_report_cycle_a_to_b_to_a_is_rejected():
    world = KnowledgeWorld()
    world.fact("f", subject="item", predicate="stolen_by", value="player")
    obs = world.observe("a", "f", details={"shirt": "blue"})
    rep_b = world.report("a", "b", obs)
    with pytest.raises(KnowledgeError, match="provenance cycle"):
        world.report("b", "a", rep_b)
    assert len(world.view("a").items) == 1

def test_longer_report_cycle_a_b_c_a_is_rejected():
    world = KnowledgeWorld()
    world.fact("f", subject="item", predicate="stolen_by", value="player")
    obs = world.observe("a", "f", details={"shirt": "blue"})
    rep_b = world.report("a", "b", obs)
    rep_c = world.report("b", "c", rep_b)
    with pytest.raises(KnowledgeError, match="provenance cycle"):
        world.report("c", "a", rep_c)

def test_independent_observer_same_fact_not_treated_as_cycle():
    world = KnowledgeWorld()
    world.fact("f", subject="item", predicate="stolen_by", value="player")
    obs_a = world.observe("a", "f", details={"shirt": "blue"})
    obs_b = world.observe("b", "f", details={"shirt": "gray"})
    world.report("a", "police", obs_a)
    world.report("b", "police", obs_b)
    assert len(world.view("police").items) == 2

def test_restore_rejects_tampered_provenance_cycle():
    world = KnowledgeWorld()
    world.fact("f", subject="item", predicate="stolen_by", value="player")
    obs = world.observe("a", "f", details={"shirt": "blue"})
    rep_b = world.report("a", "b", obs)
    snap = world.snapshot()
    snap["records"][obs]["source_record"] = rep_b
    snap["records"][obs]["source_actor"] = "b"
    snap["records"][obs]["kind"] = "report"
    with pytest.raises(KnowledgeError, match="record id does not match record kind|provenance cycle|cyclic provenance"):
        KnowledgeWorld.restore(snap)

def test_restore_rejects_actor_cycle_without_record_id_cycle():
    world = KnowledgeWorld()
    world.fact("f", subject="item", predicate="stolen_by", value="player")
    obs = world.observe("a", "f", details={"shirt": "blue"})
    rep_b = world.report("a", "b", obs)
    snap = world.snapshot()
    snap["records"]["rep_000002"] = {
        "kind": "report",
        "actor": "a",
        "details": {"shirt": "blue"},
        "source_record": rep_b,
        "source_actor": "b",
        "fact_ref": "f",
        "supersedes": [],
        "supersedes_fields": {},
        "equivalent_to": None,
    }
    snap["actor_records"]["a"].append("rep_000002")
    snap["report_counter"] = 2
    with pytest.raises(KnowledgeError, match="provenance cycle"):
        KnowledgeWorld.restore(snap)

def test_restore_rejects_record_id_cycle_with_valid_record_kinds():
    world = KnowledgeWorld()
    world.fact("f", subject="x", predicate="y", value=1)
    obs = world.observe("a", "f", details={"x": 1})
    rep_b = world.report("a", "b", obs)
    snap = world.snapshot()
    # Replace the observation with a validly named report and create a record-id cycle.
    snap["records"]["rep_000002"] = {
        "kind": "report",
        "actor": "a",
        "details": {"x": 1},
        "source_record": rep_b,
        "source_actor": "b",
        "fact_ref": "f",
    }
    del snap["records"][obs]
    snap["actor_records"]["a"] = ["rep_000002"]
    snap["records"][rep_b]["source_record"] = "rep_000002"
    snap["records"][rep_b]["source_actor"] = "a"
    snap["report_counter"] = 2
    snap["obs_counter"] = 0
    with pytest.raises(KnowledgeError, match="cyclic provenance|provenance cycle"):
        KnowledgeWorld.restore(snap)

def test_snapshot_restore_mid_chain_preserves_provenance_and_next_ids_exactly():
    left = KnowledgeWorld()
    left.fact("f", subject="player", predicate="seen", value="vault")
    obs = left.observe("a", "f", details={"shirt": "blue", "location": "east"})
    rep_b = left.report("a", "b", obs, details={"shirt": "blue"})
    rep_c = left.report("b", "c", rep_b)

    right = KnowledgeWorld.restore(json.loads(json.dumps(left.snapshot())))

    left_d = left.report("c", "d", rep_c)
    right_d = right.report("c", "d", rep_c)
    assert left_d == right_d
    assert left.view("d").as_dict() == right.view("d").as_dict()
    assert left.snapshot() == right.snapshot()

    # Continue independently after restore and ensure counters do not collide.
    left.fact("f2", subject="door", predicate="opened_by", value="player")
    right.fact("f2", subject="door", predicate="opened_by", value="player")
    left_obs2 = left.observe("x", "f2", details={"door": "north"})
    right_obs2 = right.observe("x", "f2", details={"door": "north"})
    assert left_obs2 == right_obs2 == "obs_000002"
    assert left.snapshot() == right.snapshot()
