import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld


def make_world():
    w = KnowledgeWorld()
    w.fact("f1", subject="car_17", predicate="stolen_by", value="player")
    return w

def _base_snapshot_with_report():
    w = make_world()
    obs = w.observe("a", "f1", details={"x": 1})
    w.report("a", "b", obs)
    return w.snapshot()

def _field_restore_fixture():
    w = make_world()
    old = w.observe("a", "f1", details={"shirt": "blue", "direction": "west"})
    replacement = w.observe("a", "f1", details={"shirt": "gray"}, supersedes_fields={old: ["shirt"]})
    return w, old, replacement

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
