from __future__ import annotations

from pathlib import Path
import json
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from integration.reference_bridge import ReferenceBridge, response_for


FACT_ID = "fight_001"


def _current_details(bridge: ReferenceBridge, actor: str) -> list[dict[str, Any]]:
    view = bridge.dispatch(
        {
            "op": "view",
            "actor": actor,
            "current_only": True,
            "include_provenance": True,
        }
    )
    return [item["details"] for item in view["items"]]


def _has_field(details: list[dict[str, Any]], key: str, value: Any = None) -> bool:
    for item in details:
        if key not in item:
            continue
        if value is None or item[key] == value:
            return True
    return False


def run_scenario() -> dict[str, Any]:
    bridge = ReferenceBridge()

    bridge.dispatch(
        {
            "op": "fact",
            "fact_id": FACT_ID,
            "subject": "player",
            "predicate": "fought_at",
            "value": "plaza",
        }
    )

    witness_initial = bridge.dispatch(
        {
            "op": "observe",
            "actor": "witness_a",
            "fact_id": FACT_ID,
            "details": {
                "face_seen": True,
                "shirt": "blue",
                "direction": "west",
            },
        }
    )["record_id"]

    witness_before_report = _current_details(bridge, "witness_a")

    witness_to_dispatch = bridge.dispatch(
        {
            "op": "report_current_fact",
            "speaker": "witness_a",
            "listener": "dispatch",
            "fact_id": FACT_ID,
        }
    )
    dispatch_initial_report = witness_to_dispatch["deliveries"][0]["record_id"]

    dispatch_before_broadcast = _current_details(bridge, "dispatch")

    dispatch_to_officer_a = bridge.dispatch(
        {
            "op": "report_current_fact",
            "speaker": "dispatch",
            "listener": "officer_a",
            "fact_id": FACT_ID,
        }
    )
    officer_a_dispatch_report = dispatch_to_officer_a["deliveries"][0]["record_id"]

    officer_a_before_direct_observation = _current_details(bridge, "officer_a")
    officer_b_before_broadcast = _current_details(bridge, "officer_b")

    forbidden_vehicle_forward = response_for(
        bridge,
        {
            "op": "report",
            "speaker": "dispatch",
            "listener": "officer_b",
            "source_id": dispatch_initial_report,
            "details": {"vehicle": "red_sedan"},
        },
    )

    officer_a_vehicle = bridge.dispatch(
        {
            "op": "observe",
            "actor": "officer_a",
            "fact_id": FACT_ID,
            "details": {"vehicle": "red_sedan"},
        }
    )["record_id"]

    officer_a_after_direct_observation = _current_details(bridge, "officer_a")
    officer_b_after_a_observation = _current_details(bridge, "officer_b")

    witness_correction = bridge.dispatch(
        {
            "op": "observe",
            "actor": "witness_a",
            "fact_id": FACT_ID,
            "details": {"shirt": "gray"},
            "supersedes_fields": {witness_initial: ["shirt"]},
        }
    )["record_id"]

    witness_after_correction = _current_details(bridge, "witness_a")
    dispatch_before_correction_delivery = _current_details(bridge, "dispatch")

    dispatch_correction = bridge.dispatch(
        {
            "op": "report",
            "speaker": "witness_a",
            "listener": "dispatch",
            "source_id": witness_correction,
            "supersedes_fields": {dispatch_initial_report: ["shirt"]},
        }
    )["record_id"]

    dispatch_after_correction_delivery = _current_details(bridge, "dispatch")
    officer_a_before_correction_broadcast = _current_details(bridge, "officer_a")

    bridge.dispatch(
        {
            "op": "report",
            "speaker": "dispatch",
            "listener": "officer_a",
            "source_id": dispatch_correction,
            "supersedes_fields": {officer_a_dispatch_report: ["shirt"]},
        }
    )

    bridge.dispatch(
        {
            "op": "report_current_fact",
            "speaker": "dispatch",
            "listener": "officer_b",
            "fact_id": FACT_ID,
        }
    )

    officer_a_final = _current_details(bridge, "officer_a")
    officer_b_final = _current_details(bridge, "officer_b")

    snapshot = bridge.dispatch({"op": "snapshot"})
    restored = ReferenceBridge()
    restored.dispatch({"op": "restore", "snapshot": snapshot})

    restored_officer_a = _current_details(restored, "officer_a")
    restored_officer_b = _current_details(restored, "officer_b")

    gates = {
        "witness_partial_knowledge": (
            _has_field(witness_before_report, "face_seen", True)
            and _has_field(witness_before_report, "shirt", "blue")
            and _has_field(witness_before_report, "direction", "west")
            and not _has_field(witness_before_report, "vehicle")
        ),
        "dispatch_received_only_witness_knowledge": (
            _has_field(dispatch_before_broadcast, "face_seen", True)
            and _has_field(dispatch_before_broadcast, "shirt", "blue")
            and _has_field(dispatch_before_broadcast, "direction", "west")
            and not _has_field(dispatch_before_broadcast, "vehicle")
        ),
        "officer_a_no_vehicle_before_direct_observation": (
            _has_field(officer_a_before_direct_observation, "shirt", "blue")
            and not _has_field(officer_a_before_direct_observation, "vehicle")
        ),
        "officer_b_empty_before_broadcast": officer_b_before_broadcast == [],
        "dispatch_cannot_invent_vehicle": forbidden_vehicle_forward["ok"] is False,
        "officer_a_learns_vehicle_directly": _has_field(
            officer_a_after_direct_observation, "vehicle", "red_sedan"
        ),
        "officer_a_vehicle_does_not_leak": not _has_field(
            officer_b_after_a_observation, "vehicle"
        ),
        "witness_correction_is_local_until_reported": (
            _has_field(witness_after_correction, "shirt", "gray")
            and _has_field(dispatch_before_correction_delivery, "shirt", "blue")
            and not _has_field(dispatch_before_correction_delivery, "shirt", "gray")
        ),
        "dispatch_updates_only_after_explicit_correction": (
            _has_field(dispatch_after_correction_delivery, "shirt", "gray")
            and not _has_field(dispatch_after_correction_delivery, "shirt", "blue")
        ),
        "officer_a_stays_stale_until_dispatch_broadcast": (
            _has_field(officer_a_before_correction_broadcast, "shirt", "blue")
            and not _has_field(officer_a_before_correction_broadcast, "shirt", "gray")
        ),
        "final_broadcast_preserves_local_vehicle_scope": (
            _has_field(officer_a_final, "shirt", "gray")
            and _has_field(officer_b_final, "shirt", "gray")
            and _has_field(officer_a_final, "vehicle", "red_sedan")
            and not _has_field(officer_b_final, "vehicle")
        ),
        "snapshot_restore_exact_views": (
            restored_officer_a == officer_a_final
            and restored_officer_b == officer_b_final
        ),
    }

    return {
        "scenario": "witness_dispatch_officer_v1",
        "fact_id": FACT_ID,
        "record_ids": {
            "witness_initial": witness_initial,
            "dispatch_initial_report": dispatch_initial_report,
            "officer_a_dispatch_report": officer_a_dispatch_report,
            "officer_a_vehicle": officer_a_vehicle,
            "witness_correction": witness_correction,
            "dispatch_correction": dispatch_correction,
        },
        "forbidden_vehicle_forward": forbidden_vehicle_forward,
        "final": {
            "officer_a": officer_a_final,
            "officer_b": officer_b_final,
        },
        "gates": gates,
        "pass": all(gates.values()),
    }


def main() -> None:
    result = run_scenario()
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
