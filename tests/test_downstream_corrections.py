import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from tests.helpers import (
    make_world,
    _base_snapshot_with_report,
    _field_restore_fixture,
    _out_of_order_correction_world,
)


def test_downstream_relay_cannot_reenrich_information_removed_upstream():
    world = KnowledgeWorld()
    world.fact("f", subject="player", predicate="entered", value="vault")
    obs = world.observe("a", "f", details={"shirt": "blue", "location": "vault", "face": "scar"})
    reduced = world.report("a", "b", obs, details={"shirt": "blue"})
    with pytest.raises(KnowledgeError, match="unavailable"):
        world.report("b", "c", reduced, details={"shirt": "blue", "face": "scar"})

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
