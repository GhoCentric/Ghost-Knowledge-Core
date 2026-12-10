from __future__ import annotations

from pathlib import Path
import json
import sys
from typing import Any, Mapping, TextIO

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ghost_knowledge import KnowledgeError, KnowledgeWorld


class BridgeError(ValueError):
    """Raised when an engine-facing command violates the bridge contract."""


class ReferenceBridge:
    """Small engine-neutral command bridge around KnowledgeWorld."""

    def __init__(self, world: KnowledgeWorld | None = None) -> None:
        self.world = KnowledgeWorld() if world is None else world

    @staticmethod
    def _require_command(command: Mapping[str, Any]) -> str:
        if not isinstance(command, Mapping):
            raise BridgeError("command must be a mapping")
        op = command.get("op")
        if not isinstance(op, str) or not op:
            raise BridgeError("command op must be a non-empty string")
        return op

    @staticmethod
    def _require_exact_keys(
        command: Mapping[str, Any],
        required: set[str],
        optional: set[str] | None = None,
    ) -> None:
        optional = set() if optional is None else optional
        actual = set(command)
        missing = required - actual
        extra = actual - (required | optional)
        if missing:
            raise BridgeError("missing command keys: " + ", ".join(sorted(missing)))
        if extra:
            raise BridgeError("unexpected command keys: " + ", ".join(sorted(extra)))

    def _current_records_for_fact(
        self, actor: str, fact_id: str
    ) -> list[dict[str, Any]]:
        # Host-only current record fragments for one actor/fact.
        if fact_id not in self.world._facts:
            raise BridgeError(f"unknown fact: {fact_id}")

        superseded_by, field_superseded_by = self.world._actor_supersession_indexes(actor)
        result: list[dict[str, Any]] = []

        for record_id in self.world._actor_records.get(actor, []):
            record = self.world._records[record_id]
            if record["fact_ref"] != fact_id:
                continue

            replacement_id = superseded_by.get(record_id)
            equivalent_to = record.get("equivalent_to")
            field_replacements = field_superseded_by.get(record_id, {})
            current_details = {
                key: value
                for key, value in record["details"].items()
                if key not in field_replacements
            }

            if replacement_id is not None or equivalent_to is not None or not current_details:
                continue

            result.append(
                {
                    "record_id": record_id,
                    "kind": record["kind"],
                    "details": current_details,
                    "source_actor": record["source_actor"],
                    "source_record": record["source_record"],
                }
            )

        return result

    def dispatch(self, command: Mapping[str, Any]) -> dict[str, Any]:
        op = self._require_command(command)

        if op == "fact":
            self._require_exact_keys(
                command,
                {"op", "fact_id", "subject", "predicate", "value"},
                {"metadata"},
            )
            return {
                "fact_id": self.world.fact(
                    command["fact_id"],
                    subject=command["subject"],
                    predicate=command["predicate"],
                    value=command["value"],
                    metadata=command.get("metadata"),
                )
            }

        if op == "observe":
            self._require_exact_keys(
                command,
                {"op", "actor", "fact_id", "details"},
                {"supersedes", "supersedes_fields"},
            )
            return {
                "record_id": self.world.observe(
                    command["actor"],
                    command["fact_id"],
                    details=command["details"],
                    supersedes=command.get("supersedes"),
                    supersedes_fields=command.get("supersedes_fields"),
                )
            }

        if op == "report":
            self._require_exact_keys(
                command,
                {"op", "speaker", "listener", "source_id"},
                {"details", "supersedes", "supersedes_fields"},
            )
            return {
                "record_id": self.world.report(
                    command["speaker"],
                    command["listener"],
                    command["source_id"],
                    details=command.get("details"),
                    supersedes=command.get("supersedes"),
                    supersedes_fields=command.get("supersedes_fields"),
                )
            }

        if op == "view":
            self._require_exact_keys(
                command,
                {"op", "actor"},
                {"include_provenance", "current_only", "include_status"},
            )
            return self.world.view(
                command["actor"],
                include_provenance=command.get("include_provenance", True),
                current_only=command.get("current_only", False),
                include_status=command.get("include_status", False),
            ).as_dict()

        if op == "records_for_fact":
            self._require_exact_keys(command, {"op", "actor", "fact_id"})
            return {
                "actor": command["actor"],
                "fact_id": command["fact_id"],
                "records": self._current_records_for_fact(
                    command["actor"], command["fact_id"]
                ),
            }

        if op == "report_current_fact":
            self._require_exact_keys(
                command,
                {"op", "speaker", "listener", "fact_id"},
            )
            current = self._current_records_for_fact(
                command["speaker"], command["fact_id"]
            )
            deliveries: list[dict[str, Any]] = []
            for item in current:
                delivered_id = self.world.report(
                    command["speaker"],
                    command["listener"],
                    item["record_id"],
                    details=item["details"],
                )
                deliveries.append(
                    {
                        "source_id": item["record_id"],
                        "record_id": delivered_id,
                        "details": item["details"],
                    }
                )
            return {
                "speaker": command["speaker"],
                "listener": command["listener"],
                "fact_id": command["fact_id"],
                "deliveries": deliveries,
            }

        if op == "snapshot":
            self._require_exact_keys(command, {"op"})
            return self.world.snapshot()

        if op == "restore":
            self._require_exact_keys(command, {"op", "snapshot"})
            self.world = KnowledgeWorld.restore(command["snapshot"])
            return {"restored": True}

        if op == "truth":
            self._require_exact_keys(command, {"op", "fact_id"})
            return self.world.truth(command["fact_id"])

        raise BridgeError(f"unknown bridge op: {op}")


def response_for(bridge: ReferenceBridge, command: Any) -> dict[str, Any]:
    try:
        result = bridge.dispatch(command)
    except (BridgeError, KnowledgeError, TypeError, ValueError) as exc:
        return {
            "ok": False,
            "error": {"type": type(exc).__name__, "message": str(exc)},
        }
    return {"ok": True, "result": result}


def serve_json_lines(instream: TextIO, outstream: TextIO) -> None:
    bridge = ReferenceBridge()
    for raw_line in instream:
        line = raw_line.strip()
        if not line:
            continue
        try:
            command = json.loads(line)
        except json.JSONDecodeError as exc:
            response = {
                "ok": False,
                "error": {"type": "JSONDecodeError", "message": str(exc)},
            }
        else:
            response = response_for(bridge, command)
        outstream.write(json.dumps(response, sort_keys=True, separators=(",", ":")) + "\n")
        outstream.flush()


if __name__ == "__main__":
    serve_json_lines(sys.stdin, sys.stdout)
