from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import json
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from integration.reference_bridge import ReferenceBridge, response_for

FACT_ID = "fight_001"
ACTORS = ("witness_a", "dispatch", "officer_a", "officer_b")


def _details(bridge: ReferenceBridge, actor: str) -> list[dict[str, Any]]:
    result = bridge.dispatch({"op": "view", "actor": actor, "current_only": True, "include_provenance": True})
    return [deepcopy(item["details"]) for item in result["items"]]


def _state(bridge: ReferenceBridge) -> dict[str, list[dict[str, Any]]]:
    return {actor: _details(bridge, actor) for actor in ACTORS}


def build_browser_demo() -> dict[str, Any]:
    bridge = ReferenceBridge()
    steps: list[dict[str, Any]] = []

    def capture(title, explanation, event, from_actor=None, to_actor=None, emphasis=None):
        steps.append({"index": len(steps), "title": title, "explanation": explanation, "event": event, "from": from_actor, "to": to_actor, "emphasis": emphasis, "knowledge": _state(bridge)})

    bridge.dispatch({"op": "fact", "fact_id": FACT_ID, "subject": "player", "predicate": "fought_at", "value": "plaza"})
    capture("The fight happens", "World truth exists, but nobody automatically knows it.", "world_fact", emphasis="No global knowledge")

    witness_initial = bridge.dispatch({"op": "observe", "actor": "witness_a", "fact_id": FACT_ID, "details": {"face_seen": True, "shirt": "blue", "direction": "west"}})["record_id"]
    capture("Witness A sees part of the event", "The witness sees the face, blue shirt, and westward direction. The vehicle is not observed.", "observe", to_actor="witness_a", emphasis="Partial perception")

    witness_to_dispatch = bridge.dispatch({"op": "report_current_fact", "speaker": "witness_a", "listener": "dispatch", "fact_id": FACT_ID})
    dispatch_initial_report = witness_to_dispatch["deliveries"][0]["record_id"]
    capture("Witness A calls dispatch", "Only knowledge owned by the witness moves to dispatch.", "report", from_actor="witness_a", to_actor="dispatch", emphasis="Explicit transfer")

    dispatch_to_a = bridge.dispatch({"op": "report_current_fact", "speaker": "dispatch", "listener": "officer_a", "fact_id": FACT_ID})
    officer_a_dispatch_report = dispatch_to_a["deliveries"][0]["record_id"]
    capture("Dispatch briefs Officer A", "Officer A receives face, shirt, and direction—but still no vehicle.", "broadcast", from_actor="dispatch", to_actor="officer_a", emphasis="No invented vehicle")

    forbidden = response_for(bridge, {"op": "report", "speaker": "dispatch", "listener": "officer_b", "source_id": dispatch_initial_report, "details": {"vehicle": "red_sedan"}})
    if forbidden["ok"] is not False:
        raise RuntimeError("dispatch unexpectedly invented vehicle knowledge")
    capture("Dispatch tries to invent a vehicle", "Ghost rejects the transfer because dispatch never knew a vehicle.", "blocked", from_actor="dispatch", to_actor="officer_b", emphasis="BLOCKED: unavailable to speaker")

    bridge.dispatch({"op": "observe", "actor": "officer_a", "fact_id": FACT_ID, "details": {"vehicle": "red_sedan"}})
    capture("Officer A sees the red sedan", "The vehicle becomes Officer A's private direct observation. Officer B remains unaware.", "observe", to_actor="officer_a", emphasis="Local knowledge")

    witness_correction = bridge.dispatch({"op": "observe", "actor": "witness_a", "fact_id": FACT_ID, "details": {"shirt": "gray"}, "supersedes_fields": {witness_initial: ["shirt"]}})["record_id"]
    capture("Witness A corrects the shirt color", "Witness A now knows gray. Dispatch and both officers remain stale until the correction travels.", "correction", to_actor="witness_a", emphasis="No teleporting correction")

    dispatch_correction = bridge.dispatch({"op": "report", "speaker": "witness_a", "listener": "dispatch", "source_id": witness_correction, "supersedes_fields": {dispatch_initial_report: ["shirt"]}})["record_id"]
    capture("Witness sends the correction", "Dispatch updates from blue to gray. Officer A is still stale.", "correction_report", from_actor="witness_a", to_actor="dispatch", emphasis="Correction moved one hop")

    bridge.dispatch({"op": "report", "speaker": "dispatch", "listener": "officer_a", "source_id": dispatch_correction, "supersedes_fields": {officer_a_dispatch_report: ["shirt"]}})
    capture("Dispatch corrects Officer A", "Officer A updates to gray and still retains the locally observed red sedan.", "correction_report", from_actor="dispatch", to_actor="officer_a", emphasis="Shared correction + local vehicle")

    bridge.dispatch({"op": "report_current_fact", "speaker": "dispatch", "listener": "officer_b", "fact_id": FACT_ID})
    capture("Dispatch briefs Officer B", "Officer B gets the corrected shared knowledge, but never receives Officer A's private vehicle observation.", "broadcast", from_actor="dispatch", to_actor="officer_b", emphasis="Asymmetric final knowledge")

    snapshot = bridge.dispatch({"op": "snapshot"})
    restored = ReferenceBridge()
    restored.dispatch({"op": "restore", "snapshot": snapshot})
    if _state(restored) != _state(bridge):
        raise RuntimeError("snapshot/restore changed browser-demo state")

    final = _state(bridge)
    return {
        "demo": "ghost_browser_witness_dispatch_officer_v1",
        "fact_id": FACT_ID,
        "actors": list(ACTORS),
        "steps": steps,
        "final": final,
        "claims": {
            "dispatch_cannot_invent_vehicle": True,
            "officer_a_has_vehicle": any(row.get("vehicle") == "red_sedan" for row in final["officer_a"]),
            "officer_b_has_no_vehicle": not any("vehicle" in row for row in final["officer_b"]),
            "both_officers_have_gray_shirt": all(any(row.get("shirt") == "gray" for row in final[actor]) for actor in ("officer_a", "officer_b")),
            "snapshot_restore_exact": True,
        },
    }


def main() -> None:
    print(json.dumps(build_browser_demo(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
