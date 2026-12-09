import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld


def _fail_global_scan():
    raise AssertionError("plain operation unexpectedly rebuilt a global supersession index")


def test_plain_observe_skips_global_supersession_indexes():
    world = KnowledgeWorld()
    world.fact("f1", subject="player", predicate="at", value="plaza")
    world._superseded_by_index = _fail_global_scan
    world._field_superseded_by_index = _fail_global_scan

    record_id = world.observe("npc_a", "f1", details={"shirt": "blue"})

    assert record_id == "obs_000001"


def test_plain_report_skips_global_supersession_indexes():
    world = KnowledgeWorld()
    world.fact("f1", subject="player", predicate="at", value="plaza")
    source_id = world.observe("npc_a", "f1", details={"shirt": "blue"})
    world._superseded_by_index = _fail_global_scan
    world._field_superseded_by_index = _fail_global_scan

    report_id = world.report("npc_a", "npc_b", source_id)

    assert report_id == "rep_000001"


def test_plain_view_uses_actor_local_index_not_global_index():
    world = KnowledgeWorld()
    world.fact("f1", subject="player", predicate="at", value="plaza")
    world.observe("npc_a", "f1", details={"shirt": "blue"})
    world._superseded_by_index = _fail_global_scan
    world._field_superseded_by_index = _fail_global_scan

    view = world.view("npc_a")

    assert view.has("shirt", "blue")


def test_actor_local_view_still_fails_closed_on_duplicate_whole_supersession():
    world = KnowledgeWorld()
    world.fact("f1", subject="player", predicate="at", value="plaza")
    old = world.observe("npc_a", "f1", details={"shirt": "blue"})
    r1 = world.observe("npc_a", "f1", details={"shirt": "gray"})
    r2 = world.observe("npc_a", "f1", details={"shirt": "navy"})
    world._records[r1]["supersedes"] = [old]
    world._records[r2]["supersedes"] = [old]

    with pytest.raises(KnowledgeError, match="superseded more than once"):
        world.view("npc_a")


def test_actor_local_view_still_fails_closed_on_duplicate_field_supersession():
    world = KnowledgeWorld()
    world.fact("f1", subject="player", predicate="at", value="plaza")
    old = world.observe("npc_a", "f1", details={"shirt": "blue"})
    r1 = world.observe("npc_a", "f1", details={"shirt": "gray"})
    r2 = world.observe("npc_a", "f1", details={"shirt": "navy"})
    world._records[r1]["supersedes_fields"] = {old: ["shirt"]}
    world._records[r2]["supersedes_fields"] = {old: ["shirt"]}

    with pytest.raises(KnowledgeError, match="field is superseded more than once"):
        world.view("npc_a")


def test_actor_local_view_indexes_one_valid_whole_supersession():
    world = KnowledgeWorld()
    world.fact("f1", subject="player", predicate="at", value="plaza")
    old = world.observe("npc_a", "f1", details={"shirt": "blue"})
    replacement = world.observe(
        "npc_a",
        "f1",
        details={"shirt": "gray"},
        supersedes=[old],
    )

    view = world.view("npc_a", include_status=True)
    by_id = {item["id"]: item for item in view.items}

    assert by_id[old]["superseded_by"] == replacement
    assert by_id[replacement]["superseded_by"] is None


def test_actor_local_view_indexes_one_valid_field_supersession():
    world = KnowledgeWorld()
    world.fact("f1", subject="player", predicate="at", value="plaza")
    old = world.observe(
        "npc_a",
        "f1",
        details={"shirt": "blue", "direction": "west"},
    )
    replacement = world.observe(
        "npc_a",
        "f1",
        details={"shirt": "gray"},
        supersedes_fields={old: ["shirt"]},
    )

    view = world.view("npc_a", include_status=True)
    by_id = {item["id"]: item for item in view.items}

    assert by_id[old]["superseded_fields"] == {"shirt": replacement}
    assert by_id[old]["current_details"] == {"direction": "west"}
    assert by_id[replacement]["current"] is True


def test_real_whole_correction_still_detects_global_duplicate_corruption():
    world = KnowledgeWorld()
    world.fact("f1", subject="player", predicate="at", value="plaza")
    old = world.observe("npc_a", "f1", details={"shirt": "blue"})
    r1 = world.observe("npc_a", "f1", details={"shirt": "gray"})
    r2 = world.observe("npc_a", "f1", details={"shirt": "navy"})

    world._records[r1]["supersedes"] = [old]
    world._records[r2]["supersedes"] = [old]

    with pytest.raises(KnowledgeError, match="superseded more than once"):
        world.observe(
            "npc_a",
            "f1",
            details={"shirt": "black"},
            supersedes=[r1],
        )


def test_real_field_correction_still_detects_global_duplicate_field_corruption():
    world = KnowledgeWorld()
    world.fact("f1", subject="player", predicate="at", value="plaza")
    old = world.observe("npc_a", "f1", details={"shirt": "blue"})
    r1 = world.observe("npc_a", "f1", details={"shirt": "gray"})
    r2 = world.observe("npc_a", "f1", details={"shirt": "navy"})

    world._records[r1]["supersedes_fields"] = {old: ["shirt"]}
    world._records[r2]["supersedes_fields"] = {old: ["shirt"]}

    with pytest.raises(KnowledgeError, match="field is superseded more than once"):
        world.observe(
            "npc_a",
            "f1",
            details={"shirt": "black"},
            supersedes_fields={r1: ["shirt"]},
        )
