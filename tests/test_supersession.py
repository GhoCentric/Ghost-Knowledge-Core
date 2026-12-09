import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from tests.helpers import (
    make_world,
    _base_snapshot_with_report,
    _field_restore_fixture,
    _out_of_order_correction_world,
)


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
