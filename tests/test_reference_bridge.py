import io
import json

import pytest

from ghost_knowledge import KnowledgeWorld
from integration.reference_bridge import (
    BridgeError,
    ReferenceBridge,
    response_for,
    serve_json_lines,
)


def test_bridge_fact_observe_report_view_flow():
    bridge = ReferenceBridge()
    assert bridge.dispatch({
        "op": "fact",
        "fact_id": "crime_1",
        "subject": "player",
        "predicate": "fought_at",
        "value": "plaza",
    }) == {"fact_id": "crime_1"}

    observed = bridge.dispatch({
        "op": "observe",
        "actor": "witness_a",
        "fact_id": "crime_1",
        "details": {"shirt": "blue"},
    })
    assert observed == {"record_id": "obs_000001"}

    reported = bridge.dispatch({
        "op": "report",
        "speaker": "witness_a",
        "listener": "officer_a",
        "source_id": observed["record_id"],
    })
    assert reported == {"record_id": "rep_000001"}

    officer = bridge.dispatch({"op": "view", "actor": "officer_a"})
    bystander = bridge.dispatch({"op": "view", "actor": "officer_b"})
    assert officer["items"][0]["details"] == {"shirt": "blue"}
    assert bystander == {"actor": "officer_b", "items": []}


def test_bridge_optional_fact_metadata_and_observation_corrections():
    bridge = ReferenceBridge()
    bridge.dispatch({
        "op": "fact",
        "fact_id": "f1",
        "subject": "player",
        "predicate": "at",
        "value": "plaza",
        "metadata": {"source": "host"},
    })
    old = bridge.dispatch({
        "op": "observe",
        "actor": "a",
        "fact_id": "f1",
        "details": {"shirt": "blue", "direction": "west"},
    })["record_id"]
    bridge.dispatch({
        "op": "observe",
        "actor": "a",
        "fact_id": "f1",
        "details": {"shirt": "gray"},
        "supersedes_fields": {old: ["shirt"]},
    })
    view = bridge.dispatch({
        "op": "view",
        "actor": "a",
        "current_only": True,
        "include_status": True,
        "include_provenance": False,
    })
    assert any(item["details"] == {"direction": "west"} for item in view["items"])
    assert any(item["details"] == {"shirt": "gray"} for item in view["items"])


def test_bridge_report_optional_payload_and_supersession_args():
    bridge = ReferenceBridge()
    bridge.dispatch({
        "op": "fact",
        "fact_id": "f1",
        "subject": "player",
        "predicate": "at",
        "value": "plaza",
    })
    source = bridge.dispatch({
        "op": "observe",
        "actor": "a",
        "fact_id": "f1",
        "details": {"shirt": "blue", "direction": "west"},
    })["record_id"]
    old = bridge.dispatch({
        "op": "report",
        "speaker": "a",
        "listener": "b",
        "source_id": source,
        "details": {"shirt": "blue"},
    })["record_id"]
    replacement_source = bridge.dispatch({
        "op": "observe",
        "actor": "a",
        "fact_id": "f1",
        "details": {"shirt": "gray"},
    })["record_id"]
    bridge.dispatch({
        "op": "report",
        "speaker": "a",
        "listener": "b",
        "source_id": replacement_source,
        "supersedes": [old],
        "supersedes_fields": {},
    })
    assert bridge.dispatch({
        "op": "view",
        "actor": "b",
        "current_only": True,
    })["items"][0]["details"] == {"shirt": "gray"}


def test_bridge_snapshot_restore_and_truth():
    bridge = ReferenceBridge()
    bridge.dispatch({
        "op": "fact",
        "fact_id": "f1",
        "subject": "player",
        "predicate": "at",
        "value": "plaza",
    })
    bridge.dispatch({
        "op": "observe",
        "actor": "a",
        "fact_id": "f1",
        "details": {"shirt": "blue"},
    })
    snapshot = bridge.dispatch({"op": "snapshot"})

    other = ReferenceBridge()
    assert other.dispatch({"op": "restore", "snapshot": snapshot}) == {"restored": True}
    assert other.dispatch({"op": "snapshot"}) == snapshot
    assert other.dispatch({"op": "truth", "fact_id": "f1"})["value"] == "plaza"


def test_bridge_can_wrap_existing_world():
    world = KnowledgeWorld()
    bridge = ReferenceBridge(world)
    assert bridge.world is world


@pytest.mark.parametrize(
    "command,message",
    [
        ([], "mapping"),
        ({}, "op"),
        ({"op": ""}, "op"),
        ({"op": "fact"}, "missing command keys"),
        ({
            "op": "fact",
            "fact_id": "f1",
            "subject": "s",
            "predicate": "p",
            "value": 1,
            "extra": True,
        }, "unexpected command keys"),
        ({"op": "nope"}, "unknown bridge op"),
    ],
)
def test_bridge_rejects_bad_command_shapes(command, message):
    bridge = ReferenceBridge()
    with pytest.raises(BridgeError, match=message):
        bridge.dispatch(command)


def test_response_for_returns_structured_success_and_error():
    bridge = ReferenceBridge()
    ok = response_for(bridge, {
        "op": "fact",
        "fact_id": "f1",
        "subject": "s",
        "predicate": "p",
        "value": 1,
    })
    assert ok == {"ok": True, "result": {"fact_id": "f1"}}

    error = response_for(bridge, {
        "op": "fact",
        "fact_id": "f1",
        "subject": "s",
        "predicate": "p",
        "value": 1,
    })
    assert error["ok"] is False
    assert error["error"]["type"] == "KnowledgeError"
    assert "already exists" in error["error"]["message"]


def test_response_for_catches_type_and_value_errors():
    class TypeBridge:
        def dispatch(self, command):
            raise TypeError("bad type")

    class ValueBridge:
        def dispatch(self, command):
            raise ValueError("bad value")

    assert response_for(TypeBridge(), {})["error"]["type"] == "TypeError"
    assert response_for(ValueBridge(), {})["error"]["type"] == "ValueError"


def test_json_lines_server_success_blank_and_invalid_json():
    src = io.StringIO(
        "\n"
        '{"op":"fact","fact_id":"f1","subject":"s","predicate":"p","value":1}\n'
        '{"op":"observe","actor":"a","fact_id":"f1","details":{"shirt":"blue"}}\n'
        '{"op":"view","actor":"a"}\n'
        "{bad json}\n"
    )
    dst = io.StringIO()
    serve_json_lines(src, dst)
    rows = [json.loads(line) for line in dst.getvalue().splitlines()]
    assert len(rows) == 4
    assert rows[0]["ok"] is True
    assert rows[1]["result"]["record_id"] == "obs_000001"
    assert rows[2]["result"]["items"][0]["details"] == {"shirt": "blue"}
    assert rows[3]["ok"] is False
    assert rows[3]["error"]["type"] == "JSONDecodeError"


def test_reference_bridge_direct_script_path_and_main(monkeypatch):
    from pathlib import Path
    import runpy
    import sys

    root = Path(__file__).resolve().parents[1]
    bridge_path = root / "integration" / "reference_bridge.py"

    original_path = list(sys.path)
    sys.path[:] = [entry for entry in sys.path if entry != str(root)]

    src = io.StringIO(
        '{"op":"fact","fact_id":"f_script","subject":"s","predicate":"p","value":1}\n'
    )
    dst = io.StringIO()
    monkeypatch.setattr(sys, "stdin", src)
    monkeypatch.setattr(sys, "stdout", dst)

    try:
        runpy.run_path(str(bridge_path), run_name="__main__")
    finally:
        sys.path[:] = original_path

    rows = [json.loads(line) for line in dst.getvalue().splitlines()]
    assert rows == [{"ok": True, "result": {"fact_id": "f_script"}}]


def test_records_for_fact_returns_current_fragments_with_exact_ids():
    bridge = ReferenceBridge()
    bridge.dispatch({
        "op": "fact",
        "fact_id": "fight_1",
        "subject": "player",
        "predicate": "fought_at",
        "value": "plaza",
    })
    bridge.dispatch({
        "op": "fact",
        "fact_id": "other_1",
        "subject": "player",
        "predicate": "left_by",
        "value": "car",
    })

    original = bridge.dispatch({
        "op": "observe",
        "actor": "guard_a",
        "fact_id": "fight_1",
        "details": {"shirt": "blue", "direction": "west"},
    })["record_id"]

    correction = bridge.dispatch({
        "op": "observe",
        "actor": "guard_a",
        "fact_id": "fight_1",
        "details": {"shirt": "gray"},
        "supersedes_fields": {original: ["shirt"]},
    })["record_id"]

    bridge.dispatch({
        "op": "observe",
        "actor": "guard_a",
        "fact_id": "other_1",
        "details": {"vehicle": "sedan"},
    })

    result = bridge.dispatch({
        "op": "records_for_fact",
        "actor": "guard_a",
        "fact_id": "fight_1",
    })

    assert result["records"] == [
        {
            "record_id": original,
            "kind": "observation",
            "details": {"direction": "west"},
            "source_actor": None,
            "source_record": None,
        },
        {
            "record_id": correction,
            "kind": "observation",
            "details": {"shirt": "gray"},
            "source_actor": None,
            "source_record": None,
        },
    ]


def test_records_for_fact_unknown_fact_is_host_error():
    bridge = ReferenceBridge()
    with pytest.raises(BridgeError, match="unknown fact"):
        bridge.dispatch({
            "op": "records_for_fact",
            "actor": "guard_a",
            "fact_id": "missing",
        })


def test_report_current_fact_sends_all_current_fragments_without_guessing_latest():
    bridge = ReferenceBridge()
    bridge.dispatch({
        "op": "fact",
        "fact_id": "fight_1",
        "subject": "player",
        "predicate": "fought_at",
        "value": "plaza",
    })

    original = bridge.dispatch({
        "op": "observe",
        "actor": "guard_a",
        "fact_id": "fight_1",
        "details": {"shirt": "blue", "direction": "west"},
    })["record_id"]

    correction = bridge.dispatch({
        "op": "observe",
        "actor": "guard_a",
        "fact_id": "fight_1",
        "details": {"shirt": "gray"},
        "supersedes_fields": {original: ["shirt"]},
    })["record_id"]

    result = bridge.dispatch({
        "op": "report_current_fact",
        "speaker": "guard_a",
        "listener": "guard_b",
        "fact_id": "fight_1",
    })

    assert [item["source_id"] for item in result["deliveries"]] == [
        original,
        correction,
    ]
    assert [item["details"] for item in result["deliveries"]] == [
        {"direction": "west"},
        {"shirt": "gray"},
    ]

    current = bridge.dispatch({
        "op": "view",
        "actor": "guard_b",
        "current_only": True,
        "include_provenance": True,
    })
    assert [item["details"] for item in current["items"]] == [
        {"direction": "west"},
        {"shirt": "gray"},
    ]


def test_report_current_fact_with_no_current_records_is_explicit_empty_delivery():
    bridge = ReferenceBridge()
    bridge.dispatch({
        "op": "fact",
        "fact_id": "fight_1",
        "subject": "player",
        "predicate": "fought_at",
        "value": "plaza",
    })

    result = bridge.dispatch({
        "op": "report_current_fact",
        "speaker": "guard_a",
        "listener": "guard_b",
        "fact_id": "fight_1",
    })

    assert result["deliveries"] == []


def test_report_current_fact_does_not_magically_supersede_listener_stale_state():
    bridge = ReferenceBridge()
    bridge.dispatch({
        "op": "fact",
        "fact_id": "fight_1",
        "subject": "player",
        "predicate": "fought_at",
        "value": "plaza",
    })

    original = bridge.dispatch({
        "op": "observe",
        "actor": "guard_a",
        "fact_id": "fight_1",
        "details": {"shirt": "blue"},
    })["record_id"]

    bridge.dispatch({
        "op": "report",
        "speaker": "guard_a",
        "listener": "guard_b",
        "source_id": original,
    })

    bridge.dispatch({
        "op": "observe",
        "actor": "guard_a",
        "fact_id": "fight_1",
        "details": {"shirt": "gray"},
        "supersedes": [original],
    })

    bridge.dispatch({
        "op": "report_current_fact",
        "speaker": "guard_a",
        "listener": "guard_b",
        "fact_id": "fight_1",
    })

    current = bridge.dispatch({
        "op": "view",
        "actor": "guard_b",
        "current_only": True,
    })

    assert [item["details"] for item in current["items"]] == [
        {"shirt": "blue"},
        {"shirt": "gray"},
    ]
