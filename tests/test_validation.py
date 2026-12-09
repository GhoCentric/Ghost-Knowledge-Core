import json

import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from tests.helpers import (
    make_world,
    _base_snapshot_with_report,
    _field_restore_fixture,
    _out_of_order_correction_world,
)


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

def test_truth_unknown_and_copy():
    w = make_world()
    with pytest.raises(KnowledgeError, match="unknown fact"):
        w.truth("missing")
    t = w.truth("f1")
    t["value"] = "changed"
    assert w.truth("f1")["value"] == "player"

def test_nested_subset_accepts_matching_nested_and_rejects_scalar_source_for_map():
    w = KnowledgeWorld()
    w.fact("f", subject="x", predicate="y", value=1)
    obs = w.observe("a", "f", details={"nested": {"x": 1}, "scalar": 5})
    w.report("a", "b", obs, details={"nested": {"x": 1}})
    with pytest.raises(KnowledgeError, match="unavailable"):
        w.report("a", "b", obs, details={"scalar": {"x": 1}})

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

def test_live_supersession_index_fails_closed_on_internal_duplicate_corruption():
    w = make_world()
    old = w.observe("a", "f1", details={"shirt": "blue"})
    r1 = w.observe("a", "f1", details={"shirt": "gray"})
    r2 = w.observe("a", "f1", details={"shirt": "navy"})
    w._records[r1]["supersedes"] = [old]
    w._records[r2]["supersedes"] = [old]
    with pytest.raises(KnowledgeError, match="superseded more than once"):
        w.view("a")
