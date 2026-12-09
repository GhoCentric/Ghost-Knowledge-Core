import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from tests.helpers import (
    make_world,
    _base_snapshot_with_report,
    _field_restore_fixture,
    _out_of_order_correction_world,
)


def test_report_transmits_only_speaker_information():
    w = make_world()
    obs = w.observe("guard_a", "f1", details={"suspect": "red_jacket", "place": "east"})
    rep = w.report("guard_a", "guard_b", obs, details={"suspect": "red_jacket"})
    b = w.view("guard_b").as_dict()
    assert b["items"][0]["id"] == rep
    assert b["items"][0]["details"] == {"suspect": "red_jacket"}
    assert b["items"][0]["source_actor"] == "guard_a"

def test_report_cannot_invent_information():
    w = make_world()
    obs = w.observe("guard_a", "f1", details={"suspect": "red_jacket"})
    with pytest.raises(KnowledgeError, match="unavailable"):
        w.report("guard_a", "guard_b", obs, details={"suspect": "player"})

def test_actor_cannot_report_record_they_do_not_have():
    w = make_world()
    obs = w.observe("guard_a", "f1", details={"suspect": "red_jacket"})
    with pytest.raises(KnowledgeError, match="do not possess"):
        w.report("guard_b", "guard_c", obs)

def test_reports_can_propagate_without_truth_leakage():
    w = make_world()
    obs = w.observe("guard_a", "f1", details={"suspect": "red_jacket", "place": "east"})
    rep_b = w.report("guard_a", "guard_b", obs, details={"suspect": "red_jacket"})
    w.report("guard_b", "guard_c", rep_b)
    c = w.view("guard_c").as_dict()
    assert c["items"][0]["details"] == {"suspect": "red_jacket"}
    assert "player" not in json.dumps(c)

def test_exact_report_retry_is_idempotent():
    world = KnowledgeWorld()
    world.fact("f", subject="item", predicate="stolen_by", value="player")
    obs = world.observe("a", "f", details={"shirt": "blue", "place": "east"})
    first = world.report("a", "b", obs, details={"shirt": "blue"})
    second = world.report("a", "b", obs, details={"shirt": "blue"})
    assert second == first
    assert len(world.view("b").items) == 1
    assert world.snapshot()["report_counter"] == 1

def test_repeated_partial_reports_from_one_source_preserve_each_distinct_payload_once():
    world = KnowledgeWorld()
    world.fact("f", subject="player", predicate="seen", value="vault")
    obs = world.observe(
        "a",
        "f",
        details={"shirt": "blue", "location": "east", "direction": "north"},
    )
    shirt = world.report("a", "b", obs, details={"shirt": "blue"})
    place = world.report("a", "b", obs, details={"location": "east"})
    direction = world.report("a", "b", obs, details={"direction": "north"})

    # Exact retries are idempotent, but genuinely different partial payloads survive.
    assert world.report("a", "b", obs, details={"shirt": "blue"}) == shirt
    assert world.report("a", "b", obs, details={"location": "east"}) == place
    assert world.report("a", "b", obs, details={"direction": "north"}) == direction
    items = world.view("b").as_dict()["items"]
    assert [item["id"] for item in items] == [shirt, place, direction]
    assert [item["details"] for item in items] == [
        {"shirt": "blue"},
        {"location": "east"},
        {"direction": "north"},
    ]

def test_report_from_conflicting_account_never_mutates_existing_listener_record():
    world = KnowledgeWorld()
    world.fact("f", subject="shirt", predicate="actual_color", value="navy")
    a = world.observe("a", "f", details={"color": "blue"})
    b = world.observe("b", "f", details={"color": "gray"})
    first = world.report("a", "police", a)
    before = json.loads(json.dumps(world.view("police").as_dict()))
    second = world.report("b", "police", b)
    after = world.view("police").as_dict()

    assert after["items"][0] == before["items"][0]
    assert after["items"][0]["id"] == first
    assert after["items"][1]["id"] == second
    assert after["items"][1]["details"] == {"color": "gray"}
