import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from tests.helpers import (
    make_world,
    _base_snapshot_with_report,
    _field_restore_fixture,
    _out_of_order_correction_world,
)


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
