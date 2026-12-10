import pytest

from ghost_knowledge import KnowledgeError, KnowledgeWorld


def _world():
    world = KnowledgeWorld()
    world.fact("f1", subject="player", predicate="at", value="plaza")
    return world


def test_whole_correction_validation_is_actor_local_and_still_fail_closed():
    world = _world()
    old_a = world.observe("a", "f1", details={"shirt": "blue"})
    old_b = world.observe("b", "f1", details={"shirt": "green"})
    b1 = world.observe("b", "f1", details={"shirt": "gray"})
    b2 = world.observe("b", "f1", details={"shirt": "black"})

    world._records[b1]["supersedes"] = [old_b]
    world._records[b2]["supersedes"] = [old_b]

    replacement_a = world.observe(
        "a",
        "f1",
        details={"shirt": "navy"},
        supersedes=[old_a],
    )
    assert replacement_a

    with pytest.raises(KnowledgeError, match="superseded more than once"):
        world.observe(
            "b",
            "f1",
            details={"shirt": "white"},
            supersedes=[b1],
        )


def test_field_correction_validation_is_actor_local_and_still_fail_closed():
    world = _world()
    old_a = world.observe("a", "f1", details={"shirt": "blue", "direction": "west"})
    old_b = world.observe("b", "f1", details={"shirt": "green", "direction": "east"})
    b1 = world.observe("b", "f1", details={"shirt": "gray"})
    b2 = world.observe("b", "f1", details={"shirt": "black"})

    world._records[b1]["supersedes_fields"] = {old_b: ["shirt"]}
    world._records[b2]["supersedes_fields"] = {old_b: ["shirt"]}

    replacement_a = world.observe(
        "a",
        "f1",
        details={"shirt": "navy"},
        supersedes_fields={old_a: ["shirt"]},
    )
    assert replacement_a
    assert world.view("a", current_only=True).has("direction", "west")

    with pytest.raises(KnowledgeError, match="field is superseded more than once"):
        world.observe(
            "b",
            "f1",
            details={"shirt": "white"},
            supersedes_fields={b1: ["shirt"]},
        )
