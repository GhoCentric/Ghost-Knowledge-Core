import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from tests.helpers import (
    make_world,
    _base_snapshot_with_report,
    _field_restore_fixture,
    _out_of_order_correction_world,
)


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
