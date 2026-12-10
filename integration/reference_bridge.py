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
