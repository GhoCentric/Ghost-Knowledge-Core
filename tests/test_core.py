import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld


def make_world():
    w = KnowledgeWorld()
    w.fact("f1", subject="car_17", predicate="stolen_by", value="player")
    return w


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


def test_view_has_helper():
    w = make_world()
    w.observe("guard_a", "f1", details={"suspect": "red_jacket"})
    view = w.view("guard_a")
    assert view.has("suspect")
    assert view.has("suspect", "red_jacket")
    assert not view.has("suspect", "blue_jacket")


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


def test_fact_duplicate_and_bad_ids_and_metadata_type():
    w = KnowledgeWorld()
    with pytest.raises(KnowledgeError, match="fact_id"):
        w.fact("", subject="x", predicate="y", value=1)
    with pytest.raises(KnowledgeError, match="subject"):
        w.fact("f", subject="", predicate="y", value=1)
    with pytest.raises(KnowledgeError, match="predicate"):
        w.fact("f", subject="x", predicate="", value=1)
    with pytest.raises(KnowledgeError, match="mapping"):
        w.fact("f", subject="x", predicate="y", value=1, metadata=123)
    w.fact("f", subject="x", predicate="y", value=1)
    with pytest.raises(KnowledgeError, match="already exists"):
        w.fact("f", subject="x", predicate="y", value=1)


def test_observe_validation_paths():
    w = KnowledgeWorld()
    with pytest.raises(KnowledgeError, match="actor"):
        w.observe("", "missing", details={"x": 1})
    with pytest.raises(KnowledgeError, match="unknown fact"):
        w.observe("a", "missing", details={"x": 1})
    w.fact("f", subject="x", predicate="y", value=1)
    with pytest.raises(KnowledgeError, match="mapping"):
        w.observe("a", "f", details=123)
    with pytest.raises(KnowledgeError, match="cannot be empty"):
        w.observe("a", "f", details={})


def test_report_validation_paths_and_nested_subset():
    w = KnowledgeWorld()
    w.fact("f", subject="x", predicate="y", value=1)
    obs = w.observe("a", "f", details={"desc": {"color": "red", "size": "tall"}, "place": "east"})
    with pytest.raises(KnowledgeError, match="speaker"):
        w.report("", "b", obs)
    with pytest.raises(KnowledgeError, match="listener"):
        w.report("a", "", obs)
    with pytest.raises(KnowledgeError, match="unknown source"):
        w.report("a", "b", "nope")
    with pytest.raises(KnowledgeError, match="cannot be empty"):
        w.report("a", "b", obs, details={})
    with pytest.raises(KnowledgeError, match="mapping"):
        w.report("a", "b", obs, details=123)
    with pytest.raises(KnowledgeError, match="unavailable"):
        w.report("a", "b", obs, details={"missing": 1})
    with pytest.raises(KnowledgeError, match="unavailable"):
        w.report("a", "b", obs, details={"desc": {"color": "blue"}})
    with pytest.raises(KnowledgeError, match="unavailable"):
        w.report("a", "b", obs, details={"desc": "red"})
    rep = w.report("a", "b", obs, details={"desc": {"color": "red"}})
    assert w.view("b").as_dict()["items"][0]["id"] == rep


def test_view_without_provenance_and_bad_actor():
    w = make_world()
    obs = w.observe("a", "f1", details={"x": 1})
    item = w.view("a", include_provenance=False).as_dict()["items"][0]
    assert item == {"id": obs, "kind": "observation", "details": {"x": 1}}
    with pytest.raises(KnowledgeError, match="actor"):
        w.view("")


def test_truth_unknown_and_copy():
    w = make_world()
    with pytest.raises(KnowledgeError, match="unknown fact"):
        w.truth("missing")
    t = w.truth("f1")
    t["value"] = "changed"
    assert w.truth("f1")["value"] == "player"


def _base_snapshot_with_report():
    w = make_world()
    obs = w.observe("a", "f1", details={"x": 1})
    w.report("a", "b", obs)
    return w.snapshot()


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


def test_nested_subset_accepts_matching_nested_and_rejects_scalar_source_for_map():
    w = KnowledgeWorld()
    w.fact("f", subject="x", predicate="y", value=1)
    obs = w.observe("a", "f", details={"nested": {"x": 1}, "scalar": 5})
    w.report("a", "b", obs, details={"nested": {"x": 1}})
    with pytest.raises(KnowledgeError, match="unavailable"):
        w.report("a", "b", obs, details={"scalar": {"x": 1}})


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


def test_exact_report_retry_is_idempotent():
    world = KnowledgeWorld()
    world.fact("f", subject="item", predicate="stolen_by", value="player")
    obs = world.observe("a", "f", details={"shirt": "blue", "place": "east"})
    first = world.report("a", "b", obs, details={"shirt": "blue"})
    second = world.report("a", "b", obs, details={"shirt": "blue"})
    assert second == first
    assert len(world.view("b").items) == 1
    assert world.snapshot()["report_counter"] == 1


def test_same_source_can_deliver_distinct_payload_without_false_deduplication():
    world = KnowledgeWorld()
    world.fact("f", subject="item", predicate="stolen_by", value="player")
    obs = world.observe("a", "f", details={"shirt": "blue", "place": "east"})
    first = world.report("a", "b", obs, details={"shirt": "blue"})
    second = world.report("a", "b", obs, details={"place": "east"})
    assert second != first
    assert len(world.view("b").items) == 2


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


# v0.0.4 adversarial hardening: long chains, save integrity, strict JSON safety.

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


def test_downstream_relay_cannot_reenrich_information_removed_upstream():
    world = KnowledgeWorld()
    world.fact("f", subject="player", predicate="entered", value="vault")
    obs = world.observe("a", "f", details={"shirt": "blue", "location": "vault", "face": "scar"})
    reduced = world.report("a", "b", obs, details={"shirt": "blue"})
    with pytest.raises(KnowledgeError, match="unavailable"):
        world.report("b", "c", reduced, details={"shirt": "blue", "face": "scar"})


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


def test_actor_view_is_detached_from_world_state():
    world = make_world()
    world.observe("a", "f1", details={"nested": {"color": "blue"}})
    view = world.view("a")
    view.items[0]["details"]["nested"]["color"] = "tampered"
    assert world.view("a").items[0]["details"]["nested"]["color"] == "blue"


def test_restore_rejects_non_mapping_fact_entry():
    snap = _base_snapshot_with_report()
    snap["facts"]["f1"] = ["bad"]
    with pytest.raises(KnowledgeError, match="fact must be a mapping"):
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

# v0.0.5 adversarial chain hardening: conflicting accounts, partial relays,
# restore-in-the-middle continuation, and deterministic high-volume interleaving.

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


def test_restore_mid_chain_still_blocks_return_to_pre_restore_actor():
    world = KnowledgeWorld()
    world.fact("f", subject="player", predicate="seen", value="vault")
    obs = world.observe("a", "f", details={"shirt": "blue"})
    rep_b = world.report("a", "b", obs)
    restored = KnowledgeWorld.restore(world.snapshot())
    rep_c = restored.report("b", "c", rep_b)
    with pytest.raises(KnowledgeError, match="provenance cycle"):
        restored.report("c", "a", rep_c)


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

# explicit correction/supersession semantics inherited from v0.0.8.

def test_conflicting_accounts_coexist_until_host_explicitly_supersedes():
    w = make_world()
    oa = w.observe("a", "f1", details={"shirt": "blue"})
    ob = w.observe("b", "f1", details={"shirt": "gray"})
    ra = w.report("a", "police", oa)
    rb = w.report("b", "police", ob)
    items = w.view("police", include_status=True).items
    assert [item["id"] for item in items] == [ra, rb]
    assert all(item["current"] for item in items)
    assert all(item["superseded_by"] is None for item in items)


def test_direct_observation_can_explicitly_supersede_older_report_for_same_actor():
    w = make_world()
    oa = w.observe("a", "f1", details={"shirt": "blue"})
    old = w.report("a", "police", oa)
    replacement = w.observe(
        "police",
        "f1",
        details={"shirt": "gray", "basis": "direct_view"},
        supersedes=[old],
    )
    history = {item["id"]: item for item in w.view("police", include_status=True).items}
    assert history[old]["current"] is False
    assert history[old]["superseded_by"] == replacement
    assert history[replacement]["current"] is True
    assert [item["id"] for item in w.view("police", current_only=True).items] == [replacement]


def test_report_can_explicitly_supersede_older_report_without_deleting_history():
    w = make_world()
    oa = w.observe("a", "f1", details={"shirt": "blue"})
    ob = w.observe("b", "f1", details={"shirt": "gray"})
    old = w.report("a", "police", oa)
    replacement = w.report("b", "police", ob, supersedes=[old])
    assert len(w.view("police").items) == 2
    current = w.view("police", current_only=True, include_status=True).items
    assert len(current) == 1
    assert current[0]["id"] == replacement
    assert current[0]["details"] == {"shirt": "gray"}


def test_supersession_retry_is_idempotent():
    w = make_world()
    old_obs = w.observe("a", "f1", details={"shirt": "blue"})
    old = w.report("a", "police", old_obs)
    correction_source = w.observe("b", "f1", details={"shirt": "gray"})
    first = w.report("b", "police", correction_source, supersedes=[old])
    second = w.report("b", "police", correction_source, supersedes=[old])
    assert second == first
    assert len(w.view("police").items) == 2


def test_supersession_rejects_unknown_duplicate_nonlist_cross_actor_and_cross_fact_targets():
    w = make_world()
    oa = w.observe("a", "f1", details={"shirt": "blue"})
    old = w.report("a", "police", oa)
    with pytest.raises(KnowledgeError, match="list"):
        w.observe("police", "f1", details={"shirt": "gray"}, supersedes=(old,))
    with pytest.raises(KnowledgeError, match="duplicate"):
        w.observe("police", "f1", details={"shirt": "gray"}, supersedes=[old, old])
    with pytest.raises(KnowledgeError, match="unknown"):
        w.observe("police", "f1", details={"shirt": "gray"}, supersedes=["rep_999999"])
    with pytest.raises(KnowledgeError, match="do not possess"):
        w.observe("a", "f1", details={"shirt": "gray"}, supersedes=[old])
    w.fact("f2", subject="other", predicate="state", value="x")
    with pytest.raises(KnowledgeError, match="one fact lineage"):
        w.observe("police", "f2", details={"state": "y"}, supersedes=[old])


def test_record_cannot_be_superseded_twice_but_chain_can_continue_from_current_record():
    w = make_world()
    oa = w.observe("a", "f1", details={"shirt": "blue"})
    old = w.report("a", "police", oa)
    middle = w.observe("police", "f1", details={"shirt": "gray"}, supersedes=[old])
    with pytest.raises(KnowledgeError, match="already superseded"):
        w.observe("police", "f1", details={"shirt": "green"}, supersedes=[old])
    newest = w.observe("police", "f1", details={"shirt": "navy"}, supersedes=[middle])
    current = w.view("police", current_only=True).items
    assert [item["id"] for item in current] == [newest]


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


def test_restore_migrates_v1_snapshot_to_unsuperseded_v2_records():
    w = make_world()
    obs = w.observe("a", "f1", details={"shirt": "blue"})
    w.report("a", "b", obs)
    snap = w.snapshot()
    snap["snapshot_version"] = 1
    for record in snap["records"].values():
        record.pop("supersedes")
    restored = KnowledgeWorld.restore(snap)
    migrated = restored.snapshot()
    assert migrated["snapshot_version"] == 4
    assert all(record["supersedes"] == [] for record in migrated["records"].values())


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


def test_restore_rejects_multiple_superseders_and_supersession_cycle():
    w = make_world()
    src = w.observe("a", "f1", details={"shirt": "blue"})
    old = w.report("a", "police", src)
    n1 = w.observe("police", "f1", details={"shirt": "gray"})
    n2 = w.observe("police", "f1", details={"shirt": "navy"})

    bad = w.snapshot()
    bad["records"][n1]["supersedes"] = [old]
    bad["records"][n2]["supersedes"] = [old]
    with pytest.raises(KnowledgeError, match="superseded more than once"):
        KnowledgeWorld.restore(bad)

    bad = w.snapshot()
    bad["records"][n1]["supersedes"] = [n2]
    bad["records"][n2]["supersedes"] = [n1]
    with pytest.raises(KnowledgeError, match="cyclic supersession"):
        KnowledgeWorld.restore(bad)


def test_restore_rejects_nonmapping_and_bad_supersedes_shapes_and_self_supersession():
    w = make_world()
    obs = w.observe("a", "f1", details={"shirt": "blue"})

    bad = w.snapshot()
    bad["records"][obs]["supersedes"] = "not-a-list"
    with pytest.raises(KnowledgeError, match="must be a list"):
        KnowledgeWorld.restore(bad)

    bad = w.snapshot()
    bad["records"][obs]["supersedes"] = [obs, obs]
    with pytest.raises(KnowledgeError, match="duplicates"):
        KnowledgeWorld.restore(bad)

    bad = w.snapshot()
    bad["records"][obs]["supersedes"] = [obs]
    with pytest.raises(KnowledgeError, match="cannot supersede itself"):
        KnowledgeWorld.restore(bad)

    bad = w.snapshot()
    bad["snapshot_version"] = 1
    bad["records"][obs] = "not-a-record"
    with pytest.raises(KnowledgeError, match="record must be a mapping"):
        KnowledgeWorld.restore(bad)


def test_restore_migrates_empty_v1_snapshot():
    w = KnowledgeWorld()
    snap = w.snapshot()
    snap["snapshot_version"] = 1
    restored = KnowledgeWorld.restore(snap)
    assert restored.snapshot()["snapshot_version"] == 4


def test_live_supersession_index_fails_closed_on_internal_duplicate_corruption():
    w = make_world()
    old = w.observe("a", "f1", details={"shirt": "blue"})
    r1 = w.observe("a", "f1", details={"shirt": "gray"})
    r2 = w.observe("a", "f1", details={"shirt": "navy"})
    w._records[r1]["supersedes"] = [old]
    w._records[r2]["supersedes"] = [old]
    with pytest.raises(KnowledgeError, match="superseded more than once"):
        w.view("a")


def test_restore_rejects_nonmapping_v2_record_cleanly():
    w = make_world()
    obs = w.observe("a", "f1", details={"shirt": "blue"})
    bad = w.snapshot()
    bad["records"][obs] = "not-a-record"
    with pytest.raises(KnowledgeError, match="record must be a mapping"):
        KnowledgeWorld.restore(bad)


# v0.0.9 field-level partial supersession semantics.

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


def test_partial_and_full_supersession_cannot_target_same_record_in_one_replacement():
    w = make_world()
    src = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    old = w.report("a", "police", src)
    with pytest.raises(KnowledgeError, match="both fully and partially"):
        w.observe(
            "police", "f1", details={"shirt_color": "gray"},
            supersedes=[old], supersedes_fields={old: ["shirt_color"]}
        )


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


def _field_restore_fixture():
    w = make_world()
    old = w.observe("a", "f1", details={"shirt": "blue", "direction": "west"})
    replacement = w.observe("a", "f1", details={"shirt": "gray"}, supersedes_fields={old: ["shirt"]})
    return w, old, replacement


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


def test_restore_rejects_same_target_full_and_partial_in_one_record():
    w, old, replacement = _field_restore_fixture()
    bad = w.snapshot()
    bad["records"][replacement]["supersedes"] = [old]
    with pytest.raises(KnowledgeError, match="both fully and partially"):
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

# v0.0.10 downstream correction isolation invariants.
def test_source_partial_correction_does_not_magically_update_downstream_actor():
    w = make_world()
    source_old = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    downstream_old = w.report("a", "b", source_old)

    source_new = w.observe(
        "a", "f1", details={"shirt_color": "gray"},
        supersedes_fields={source_old: ["shirt_color"]},
    )
    assert source_new

    current_b = w.view("b", current_only=True)
    assert current_b.has("shirt_color", "blue")
    assert current_b.has("direction", "west")
    assert not current_b.has("shirt_color", "gray")
    assert [item["id"] for item in current_b.items] == [downstream_old]


def test_explicit_downstream_correction_updates_only_communicated_field():
    w = make_world()
    source_old = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    downstream_old = w.report("a", "b", source_old)
    source_new = w.observe(
        "a", "f1", details={"shirt_color": "gray"},
        supersedes_fields={source_old: ["shirt_color"]},
    )

    downstream_new = w.report(
        "a", "b", source_new,
        details={"shirt_color": "gray"},
        supersedes_fields={downstream_old: ["shirt_color"]},
    )

    current = w.view("b", current_only=True, include_status=True).items
    assert [item["details"] for item in current] == [
        {"direction": "west"},
        {"shirt_color": "gray"},
    ]
    assert current[0]["superseded_fields"] == {"shirt_color": downstream_new}
    assert current[1]["superseded_fields"] == {}


def test_downstream_correction_is_listener_specific():
    w = make_world()
    source_old = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    b_old = w.report("a", "b", source_old)
    c_old = w.report("a", "c", source_old)
    source_new = w.observe(
        "a", "f1", details={"shirt_color": "gray"},
        supersedes_fields={source_old: ["shirt_color"]},
    )

    w.report("a", "b", source_new, supersedes_fields={b_old: ["shirt_color"]})

    assert w.view("b", current_only=True).has("shirt_color", "gray")
    assert not w.view("b", current_only=True).has("shirt_color", "blue")
    assert w.view("c", current_only=True).has("shirt_color", "blue")
    assert not w.view("c", current_only=True).has("shirt_color", "gray")
    assert [item["id"] for item in w.view("c", current_only=True).items] == [c_old]


def test_downstream_correction_state_survives_snapshot_restore():
    w = make_world()
    source_old = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    b_old = w.report("a", "b", source_old)
    source_new = w.observe(
        "a", "f1", details={"shirt_color": "gray"},
        supersedes_fields={source_old: ["shirt_color"]},
    )
    restored = KnowledgeWorld.restore(w.snapshot())

    assert restored.view("b", current_only=True).has("shirt_color", "blue")
    restored.report(
        "a", "b", source_new,
        supersedes_fields={b_old: ["shirt_color"]},
    )
    assert restored.view("b", current_only=True).has("shirt_color", "gray")
    assert restored.view("b", current_only=True).has("direction", "west")

# v0.0.11 branching downstream correction invariants.
def test_branching_correction_mutates_only_target_listener_history():
    w = make_world()
    source_old = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    b_old = w.report("a", "b", source_old)
    c_old = w.report("a", "c", source_old)
    source_new = w.observe(
        "a", "f1", details={"shirt_color": "gray"},
        supersedes_fields={source_old: ["shirt_color"]},
    )
    b_new = w.report(
        "a", "b", source_new,
        supersedes_fields={b_old: ["shirt_color"]},
    )

    b_history = w.view("b", include_status=True).items
    c_history = w.view("c", include_status=True).items
    assert b_history[0]["superseded_fields"] == {"shirt_color": b_new}
    assert b_history[1]["superseded_fields"] == {}
    assert len(c_history) == 1
    assert c_history[0]["id"] == c_old
    assert c_history[0]["superseded_fields"] == {}


def test_branching_correction_remains_isolated_after_snapshot_restore():
    w = make_world()
    source_old = w.observe("a", "f1", details={"shirt_color": "blue", "direction": "west"})
    b_old = w.report("a", "b", source_old)
    w.report("a", "c", source_old)
    source_new = w.observe(
        "a", "f1", details={"shirt_color": "gray"},
        supersedes_fields={source_old: ["shirt_color"]},
    )
    w.report("a", "b", source_new, supersedes_fields={b_old: ["shirt_color"]})

    restored = KnowledgeWorld.restore(w.snapshot())
    assert restored.view("b", current_only=True).has("shirt_color", "gray")
    assert not restored.view("b", current_only=True).has("shirt_color", "blue")
    assert restored.view("c", current_only=True).has("shirt_color", "blue")
    assert not restored.view("c", current_only=True).has("shirt_color", "gray")


# v0.0.12 hardening: out-of-order equivalent correction delivery.

def _out_of_order_correction_world():
    w = KnowledgeWorld()
    w.fact("f_ooo", subject="suspect", predicate="description", value={"shirt_color": "navy", "direction": "west"})
    a_old = w.observe("npc_a", "f_ooo", details={"shirt_color": "blue", "direction": "west"})
    b_old = w.report("npc_a", "npc_b", a_old)
    a_new = w.observe(
        "npc_a",
        "f_ooo",
        details={"shirt_color": "gray"},
        supersedes_fields={a_old: ["shirt_color"]},
    )
    c_new = w.report("npc_a", "npc_c", a_new, details={"shirt_color": "gray"})
    c_to_b = w.report(
        "npc_c",
        "npc_b",
        c_new,
        details={"shirt_color": "gray"},
        supersedes_fields={b_old: ["shirt_color"]},
    )
    return w, a_new, b_old, c_to_b


def test_out_of_order_equivalent_correction_preserves_second_delivery_without_duplicate_current_state():
    w, a_new, b_old, c_to_b = _out_of_order_correction_world()
    late = w.report(
        "npc_a",
        "npc_b",
        a_new,
        details={"shirt_color": "gray"},
        supersedes_fields={b_old: ["shirt_color"]},
    )
    assert late != c_to_b

    current = [item["details"] for item in w.view("npc_b", current_only=True).items]
    assert current == [{"direction": "west"}, {"shirt_color": "gray"}]

    history = {item["id"]: item for item in w.view("npc_b", include_status=True).items}
    assert history[late]["equivalent_to"] == c_to_b
    assert history[late]["current"] is False
    assert history[late]["source_actor"] == "npc_a"
    assert history[c_to_b]["source_actor"] == "npc_c"


def test_out_of_order_exact_retry_returns_same_late_delivery():
    w, a_new, b_old, _ = _out_of_order_correction_world()
    first = w.report(
        "npc_a", "npc_b", a_new,
        details={"shirt_color": "gray"},
        supersedes_fields={b_old: ["shirt_color"]},
    )
    second = w.report(
        "npc_a", "npc_b", a_new,
        details={"shirt_color": "gray"},
        supersedes_fields={b_old: ["shirt_color"]},
    )
    assert first == second


def test_out_of_order_equivalent_delivery_survives_snapshot_restore():
    w, a_new, b_old, _ = _out_of_order_correction_world()
    late = w.report(
        "npc_a", "npc_b", a_new,
        details={"shirt_color": "gray"},
        supersedes_fields={b_old: ["shirt_color"]},
    )
    restored = KnowledgeWorld.restore(w.snapshot())
    assert restored.snapshot() == w.snapshot()
    history = {item["id"]: item for item in restored.view("npc_b", include_status=True).items}
    assert history[late]["equivalent_to"] is not None
    assert [item["details"] for item in restored.view("npc_b", current_only=True).items] == [
        {"direction": "west"},
        {"shirt_color": "gray"},
    ]


def test_restore_rejects_invalid_equivalent_delivery_metadata():
    w, a_new, b_old, _ = _out_of_order_correction_world()
    late = w.report(
        "npc_a", "npc_b", a_new,
        details={"shirt_color": "gray"},
        supersedes_fields={b_old: ["shirt_color"]},
    )

    s = json.loads(json.dumps(w.snapshot()))
    s["records"][late]["equivalent_to"] = "missing"
    with pytest.raises(KnowledgeError, match="equivalent_to references invalid record"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(w.snapshot()))
    target = s["records"][late]["equivalent_to"]
    s["records"][late]["details"] = {"shirt_color": "blue"}
    with pytest.raises(KnowledgeError, match="payload must match"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(w.snapshot()))
    s["records"][target]["equivalent_to"] = late
    with pytest.raises(KnowledgeError, match="cannot chain"):
        KnowledgeWorld.restore(s)


def test_redundant_correction_helper_falls_through_to_normal_validation_for_bad_targets():
    w = KnowledgeWorld()
    w.fact("f", subject="s", predicate="p", value=True)
    src = w.observe("a", "f", details={"shirt_color": "gray"})

    with pytest.raises(KnowledgeError, match="unknown record"):
        w.report("a", "b", src, supersedes_fields={"missing": ["shirt_color"]})

    foreign = w.observe("a", "f", details={"shirt_color": "blue"})
    with pytest.raises(KnowledgeError, match="do not possess"):
        w.report("a", "b", src, supersedes_fields={foreign: ["shirt_color"]})


def test_redundant_correction_requires_matching_value_and_exact_semantic_payload():
    w, a_new, b_old, _ = _out_of_order_correction_world()

    navy = w.observe("npc_a", "f_ooo", details={"shirt_color": "navy"})
    with pytest.raises(KnowledgeError, match="already superseded"):
        w.report(
            "npc_a", "npc_b", navy,
            details={"shirt_color": "navy"},
            supersedes_fields={b_old: ["shirt_color"]},
        )

    expanded = w.observe("npc_a", "f_ooo", details={"shirt_color": "gray", "direction": "west"})
    with pytest.raises(KnowledgeError, match="already superseded"):
        w.report(
            "npc_a", "npc_b", expanded,
            details={"shirt_color": "gray", "direction": "west"},
            supersedes_fields={b_old: ["shirt_color"]},
        )


def test_redundant_correction_does_not_merge_multiple_existing_semantic_targets():
    w = KnowledgeWorld()
    w.fact("f", subject="s", predicate="p", value=True)
    src = w.observe("a", "f", details={"shirt_color": "blue", "direction": "west"})
    old = w.report("a", "b", src)
    w.observe("b", "f", details={"shirt_color": "gray"}, supersedes_fields={old: ["shirt_color"]})
    w.observe("b", "f", details={"direction": "north"}, supersedes_fields={old: ["direction"]})
    combined = w.observe("a", "f", details={"shirt_color": "gray", "direction": "north"})
    with pytest.raises(KnowledgeError, match="already superseded"):
        w.report(
            "a", "b", combined,
            supersedes_fields={old: ["shirt_color", "direction"]},
        )


def test_redundant_correction_fails_closed_if_live_semantic_target_is_internally_corrupted():
    w, a_new, b_old, c_to_b = _out_of_order_correction_world()

    # Wrong target ownership: helper must refuse equivalence and normal validation
    # must still fail closed on the already-superseded field.
    w._records[c_to_b]["actor"] = "other"
    with pytest.raises(KnowledgeError, match="already superseded"):
        w.report(
            "npc_a", "npc_b", a_new,
            details={"shirt_color": "gray"},
            supersedes_fields={b_old: ["shirt_color"]},
        )

    w._records[c_to_b]["actor"] = "npc_b"
    w._records[c_to_b]["equivalent_to"] = b_old
    with pytest.raises(KnowledgeError, match="already superseded"):
        w.report(
            "npc_a", "npc_b", a_new,
            details={"shirt_color": "gray"},
            supersedes_fields={b_old: ["shirt_color"]},
        )


def test_restore_rejects_equivalent_marker_on_observation_and_cross_actor_target():
    w, a_new, b_old, _ = _out_of_order_correction_world()
    late = w.report(
        "npc_a", "npc_b", a_new,
        details={"shirt_color": "gray"},
        supersedes_fields={b_old: ["shirt_color"]},
    )
    snap = w.snapshot()

    s = json.loads(json.dumps(snap))
    obs_id = next(rid for rid, rec in s["records"].items() if rec["kind"] == "observation")
    s["records"][obs_id]["equivalent_to"] = s["records"][late]["equivalent_to"]
    with pytest.raises(KnowledgeError, match="only reports"):
        KnowledgeWorld.restore(s)

    s = json.loads(json.dumps(snap))
    target = s["records"][late]["equivalent_to"]
    s["records"][target]["actor"] = "npc_c"
    with pytest.raises(KnowledgeError, match="actor mismatch|actor and fact lineage"):
        KnowledgeWorld.restore(s)


def test_restore_rejects_equivalent_delivery_cross_fact_marker_before_provenance_validation():
    w, a_new, b_old, _ = _out_of_order_correction_world()
    late = w.report(
        "npc_a", "npc_b", a_new,
        details={"shirt_color": "gray"},
        supersedes_fields={b_old: ["shirt_color"]},
    )
    w.fact("f_other", subject="other", predicate="p", value=True)
    s = json.loads(json.dumps(w.snapshot()))
    s["records"][late]["fact_ref"] = "f_other"
    with pytest.raises(KnowledgeError, match="actor and fact lineage"):
        KnowledgeWorld.restore(s)
