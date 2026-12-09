import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from tests.helpers import (
    make_world,
    _base_snapshot_with_report,
    _field_restore_fixture,
    _out_of_order_correction_world,
)


def test_fact_does_not_leak_to_actor():
    w = make_world()
    assert w.view("guard_a").as_dict() == {"actor": "guard_a", "items": []}

def test_observation_is_actor_local_and_does_not_expose_truth_payload():
    w = make_world()
    obs = w.observe("guard_a", "f1", details={"suspect": "red_jacket", "place": "east"})
    a = w.view("guard_a").as_dict()
    b = w.view("guard_b").as_dict()
    assert a["items"][0]["id"] == obs
    assert a["items"][0]["details"] == {"suspect": "red_jacket", "place": "east"}
    assert "fact_ref" not in a["items"][0]
    assert "player" not in json.dumps(a)
    assert b["items"] == []

def test_view_has_helper():
    w = make_world()
    w.observe("guard_a", "f1", details={"suspect": "red_jacket"})
    view = w.view("guard_a")
    assert view.has("suspect")
    assert view.has("suspect", "red_jacket")
    assert not view.has("suspect", "blue_jacket")

def test_same_source_can_deliver_distinct_payload_without_false_deduplication():
    world = KnowledgeWorld()
    world.fact("f", subject="item", predicate="stolen_by", value="player")
    obs = world.observe("a", "f", details={"shirt": "blue", "place": "east"})
    first = world.report("a", "b", obs, details={"shirt": "blue"})
    second = world.report("a", "b", obs, details={"place": "east"})
    assert second != first
    assert len(world.view("b").items) == 2

def test_actor_view_is_detached_from_world_state():
    world = make_world()
    world.observe("a", "f1", details={"nested": {"color": "blue"}})
    view = world.view("a")
    view.items[0]["details"]["nested"]["color"] = "tampered"
    assert world.view("a").items[0]["details"]["nested"]["color"] == "blue"

def test_conflicting_independent_accounts_reach_same_listener_without_overwrite():
    world = KnowledgeWorld()
    world.fact("theft", subject="watch", predicate="taken_by", value="player")
    obs_a = world.observe("a", "theft", details={"shirt": "blue", "location": "case"})
    obs_b = world.observe("b", "theft", details={"shirt": "gray", "location": "case"})
    rep_a = world.report("a", "police", obs_a)
    rep_b = world.report("b", "police", obs_b)

    items = world.view("police").as_dict()["items"]
    assert [item["id"] for item in items] == [rep_a, rep_b]
    assert [item["details"]["shirt"] for item in items] == ["blue", "gray"]
    assert items[0]["source_actor"] == "a"
    assert items[1]["source_actor"] == "b"

def test_supersession_retry_is_idempotent():
    w = make_world()
    old_obs = w.observe("a", "f1", details={"shirt": "blue"})
    old = w.report("a", "police", old_obs)
    correction_source = w.observe("b", "f1", details={"shirt": "gray"})
    first = w.report("b", "police", correction_source, supersedes=[old])
    second = w.report("b", "police", correction_source, supersedes=[old])
    assert second == first
    assert len(w.view("police").items) == 2

def test_partial_and_full_supersession_cannot_target_same_record_in_one_replacement():
    w = make_world()
    src = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    old = w.report("a", "police", src)
    with pytest.raises(KnowledgeError, match="both fully and partially"):
        w.observe(
            "police", "f1", details={"shirt_color": "gray"},
            supersedes=[old], supersedes_fields={old: ["shirt_color"]}
        )
