import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from tests.helpers import (
    make_world,
    _base_snapshot_with_report,
    _field_restore_fixture,
    _out_of_order_correction_world,
)


def test_multiple_actors_can_observe_same_fact_with_different_payloads():
    world = KnowledgeWorld()
    world.fact("theft_001", subject="item_17", predicate="stolen_by", value="player")

    obs_a = world.observe("npc_a", "theft_001", details={"shirt_color": "blue", "saw_theft": True})
    obs_b = world.observe("npc_b", "theft_001", details={"shirt_color": "gray", "saw_theft": True})
    obs_c = world.observe("npc_c", "theft_001", details={"shirt_color": "unknown", "saw_theft": False})

    assert len({obs_a, obs_b, obs_c}) == 3
    assert world.view("npc_a").as_dict()["items"][0]["details"]["shirt_color"] == "blue"
    assert world.view("npc_b").as_dict()["items"][0]["details"]["shirt_color"] == "gray"
    assert world.view("npc_c").as_dict()["items"][0]["details"]["shirt_color"] == "unknown"
    assert world.truth("theft_001")["value"] == "player"

def test_multiple_reports_same_fact_remain_distinct_records_not_duplicate_facts():
    world = KnowledgeWorld()
    world.fact("theft_001", subject="item_17", predicate="stolen_by", value="player")
    obs_a = world.observe("npc_a", "theft_001", details={"shirt_color": "blue"})
    obs_b = world.observe("npc_b", "theft_001", details={"shirt_color": "gray"})

    rep_a = world.report("npc_a", "police", obs_a)
    rep_b = world.report("npc_b", "police", obs_b)

    view = world.view("police").as_dict()["items"]
    assert [item["id"] for item in view] == [rep_a, rep_b]
    assert [item["details"]["shirt_color"] for item in view] == ["blue", "gray"]
    snap = world.snapshot()
    assert set(snap["facts"].keys()) == {"theft_001"}
    assert snap["records"][rep_a]["fact_ref"] == "theft_001"
    assert snap["records"][rep_b]["fact_ref"] == "theft_001"

def test_observing_or_reporting_to_other_actors_does_not_change_bystander_view():
    world = KnowledgeWorld()
    before = world.view("npc_c").as_dict()
    world.fact("theft_001", subject="item_17", predicate="stolen_by", value="player")
    obs_a = world.observe("npc_a", "theft_001", details={"suspect": "blue_shirt"})
    world.observe("npc_b", "theft_001", details={"suspect": "gray_shirt"})
    world.report("npc_a", "police", obs_a)
    assert world.view("npc_c").as_dict() == before

def test_snapshot_restore_behavioral_continuation_is_exact():
    left = KnowledgeWorld()
    left.fact("theft_001", subject="item_17", predicate="stolen_by", value="player")
    obs_a = left.observe("npc_a", "theft_001", details={"shirt_color": "blue"})
    right = KnowledgeWorld.restore(left.snapshot())

    left_rep = left.report("npc_a", "npc_b", obs_a)
    right_rep = right.report("npc_a", "npc_b", obs_a)
    assert left_rep == right_rep
    assert left.view("npc_b").as_dict() == right.view("npc_b").as_dict()
    assert left.snapshot() == right.snapshot()

def test_long_relay_chain_preserves_only_transmitted_payload_and_blocks_return():
    world = KnowledgeWorld()
    world.fact("f_long", subject="player", predicate="seen_at", value="east_exit")
    source = world.observe(
        "actor_00",
        "f_long",
        details={"shirt": "blue", "location": "east", "height": "tall"},
    )
    # First hop intentionally drops height. It must never reappear downstream.
    source = world.report("actor_00", "actor_01", source, details={"shirt": "blue", "location": "east"})
    for index in range(1, 50):
        source = world.report(f"actor_{index:02d}", f"actor_{index + 1:02d}", source)
    final = world.view("actor_50").as_dict()["items"][0]
    assert final["details"] == {"shirt": "blue", "location": "east"}
    assert "height" not in final["details"]
    with pytest.raises(KnowledgeError, match="provenance cycle"):
        world.report("actor_50", "actor_00", source)

def test_many_independent_observers_same_fact_keep_distinct_payloads():
    world = KnowledgeWorld()
    world.fact("theft", subject="watch", predicate="taken_by", value="player")
    expected = {}
    for index in range(30):
        actor = f"witness_{index:02d}"
        color = "blue" if index % 3 == 0 else "gray" if index % 3 == 1 else "unknown"
        expected[actor] = color
        world.observe(actor, "theft", details={"shirt_color": color, "angle": index})
    assert set(world.snapshot()["facts"]) == {"theft"}
    for actor, color in expected.items():
        assert world.view(actor).as_dict()["items"][0]["details"]["shirt_color"] == color

def test_long_mixed_activity_never_changes_uninvolved_bystander():
    world = KnowledgeWorld()
    before = world.view("bystander").as_dict()
    for index in range(25):
        fact_id = f"f_{index:02d}"
        world.fact(fact_id, subject="player", predicate="event", value=index)
        observer = f"observer_{index:02d}"
        listener = f"listener_{index:02d}"
        obs = world.observe(observer, fact_id, details={"index": index, "seen": True})
        world.report(observer, listener, obs, details={"seen": True})
    assert world.view("bystander").as_dict() == before

def test_partial_information_can_only_shrink_or_stay_equal_across_long_relay_chain():
    world = KnowledgeWorld()
    world.fact("f", subject="player", predicate="seen", value="vault")
    source = world.observe(
        "actor_00",
        "f",
        details={"shirt": "blue", "location": "east", "direction": "north", "height": "tall"},
    )
    source = world.report(
        "actor_00", "actor_01", source,
        details={"shirt": "blue", "location": "east", "direction": "north"},
    )
    source = world.report(
        "actor_01", "actor_02", source,
        details={"shirt": "blue", "location": "east"},
    )
    source = world.report(
        "actor_02", "actor_03", source,
        details={"shirt": "blue"},
    )
    for index in range(3, 103):
        source = world.report(f"actor_{index:02d}", f"actor_{index + 1:02d}", source)

    final = world.view("actor_103").as_dict()["items"][0]["details"]
    assert final == {"shirt": "blue"}

def test_deterministic_high_volume_interleaving_preserves_uninvolved_actor_and_exact_counts():
    world = KnowledgeWorld()
    untouched_before = world.view("untouched").as_dict()
    expected_reports = 0
    expected_observations = 0

    # Deterministic stress schedule: no RNG, but deliberately interleaved.
    for index in range(1, 121):
        fact_id = f"evt_{index:03d}"
        observer = f"w_{index % 17:02d}"
        relay = f"r_{index % 19:02d}"
        sink = f"s_{index % 23:02d}"
        world.fact(fact_id, subject="player", predicate="event", value=index)
        obs = world.observe(
            observer,
            fact_id,
            details={"event": index, "parity": "even" if index % 2 == 0 else "odd"},
        )
        expected_observations += 1
        first = world.report(observer, relay, obs, details={"event": index})
        expected_reports += 1
        world.report(relay, sink, first)
        expected_reports += 1

        # Exact retries must not inflate the report count.
        assert world.report(observer, relay, obs, details={"event": index}) == first

        if index % 15 == 0:
            world = KnowledgeWorld.restore(json.loads(json.dumps(world.snapshot())))

    snap = world.snapshot()
    assert snap["obs_counter"] == expected_observations
    assert snap["report_counter"] == expected_reports
    assert len(snap["records"]) == expected_observations + expected_reports
    assert world.view("untouched").as_dict() == untouched_before
