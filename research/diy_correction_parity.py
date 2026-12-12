"""Fresh DIY correction engine for parity testing against Ghost.

Research-only.  It intentionally implements only the correction/history surface
required by the parity probe.
"""

from __future__ import annotations

from copy import deepcopy
import json
from typing import Any, Mapping


class DiyCorrectionError(ValueError):
    pass


def _copy(value: Any) -> Any:
    try:
        return json.loads(json.dumps(value, allow_nan=False, sort_keys=True))
    except (TypeError, ValueError) as exc:
        raise DiyCorrectionError("strict JSON required") from exc


def _subset(candidate: Mapping[str, Any], source: Mapping[str, Any]) -> bool:
    for key, value in candidate.items():
        if key not in source:
            return False
        src = source[key]
        if isinstance(value, Mapping):
            if not isinstance(src, Mapping) or not _subset(value, src):
                return False
        elif value != src:
            return False
    return True


class DiyCorrectionWorld:
    SNAPSHOT_VERSION = 1

    def __init__(self) -> None:
        self.records: dict[str, dict[str, Any]] = {}
        self.actor_records: dict[str, list[str]] = {}
        self.counter = 0

    def _new_id(self, kind: str) -> str:
        self.counter += 1
        prefix = "obs" if kind == "observation" else "rep"
        return f"{prefix}_{self.counter:06d}"

    def _get(self, record_id: str) -> dict[str, Any]:
        try:
            return self.records[record_id]
        except KeyError as exc:
            raise DiyCorrectionError("unknown record") from exc

    def _owned(self, actor: str, record_id: str) -> dict[str, Any]:
        record = self._get(record_id)
        if record["actor"] != actor:
            raise DiyCorrectionError("actor does not possess record")
        return record

    def _whole_index(self, actor: str) -> dict[str, str]:
        index: dict[str, str] = {}
        for rid in self.actor_records.get(actor, []):
            for target in self.records[rid]["supersedes"]:
                if target in index:
                    raise DiyCorrectionError("record superseded more than once")
                index[target] = rid
        return index

    def _field_index(self, actor: str) -> dict[tuple[str, str], str]:
        index: dict[tuple[str, str], str] = {}
        for rid in self.actor_records.get(actor, []):
            record = self.records[rid]
            if record.get("equivalent_to") is not None:
                continue
            for target, fields in record["supersedes_fields"].items():
                for field in fields:
                    key = (target, field)
                    if key in index:
                        raise DiyCorrectionError("field superseded more than once")
                    index[key] = rid
        return index

    def _validate_correction(
        self,
        actor: str,
        fact_id: str,
        supersedes: list[str] | None,
        supersedes_fields: Mapping[str, list[str]] | None,
    ) -> tuple[list[str], dict[str, list[str]]]:
        whole = [] if supersedes is None else list(supersedes)
        fields = {} if supersedes_fields is None else {
            key: list(value) for key, value in supersedes_fields.items()
        }

        whole_index = self._whole_index(actor)
        field_index = self._field_index(actor)

        for target in whole:
            old = self._owned(actor, target)
            if old["fact_id"] != fact_id:
                raise DiyCorrectionError("fact lineage mismatch")
            if target in whole_index:
                raise DiyCorrectionError("already superseded")

        for target, names in fields.items():
            if not names or len(names) != len(set(names)):
                raise DiyCorrectionError("invalid field list")
            old = self._owned(actor, target)
            if old["fact_id"] != fact_id:
                raise DiyCorrectionError("fact lineage mismatch")
            if target in whole_index:
                raise DiyCorrectionError("already superseded")
            for name in names:
                if name not in old["details"]:
                    raise DiyCorrectionError("field missing from target")
                if (target, name) in field_index:
                    raise DiyCorrectionError("field already superseded")

        return whole, fields

    def observe(
        self,
        actor: str,
        fact_id: str,
        details: Mapping[str, Any],
        *,
        supersedes: list[str] | None = None,
        supersedes_fields: Mapping[str, list[str]] | None = None,
    ) -> str:
        payload = _copy(dict(details))
        if not actor or not fact_id or not payload:
            raise DiyCorrectionError("actor fact and details required")
        whole, fields = self._validate_correction(
            actor, fact_id, supersedes, supersedes_fields
        )
        rid = self._new_id("observation")
        self.records[rid] = {
            "id": rid,
            "kind": "observation",
            "actor": actor,
            "fact_id": fact_id,
            "details": payload,
            "source_actor": None,
            "source_record": None,
            "provenance": [actor],
            "supersedes": whole,
            "supersedes_fields": fields,
            "equivalent_to": None,
        }
        self.actor_records.setdefault(actor, []).append(rid)
        return rid

    def report(
        self,
        speaker: str,
        listener: str,
        source_id: str,
        *,
        details: Mapping[str, Any] | None = None,
        supersedes: list[str] | None = None,
        supersedes_fields: Mapping[str, list[str]] | None = None,
    ) -> str:
        source = self._owned(speaker, source_id)
        if listener in source["provenance"]:
            raise DiyCorrectionError("provenance cycle")
        payload = deepcopy(source["details"]) if details is None else _copy(dict(details))
        if not payload or not _subset(payload, source["details"]):
            raise DiyCorrectionError("report unavailable information")

        whole = [] if supersedes is None else list(supersedes)
        fields = {} if supersedes_fields is None else {
            key: list(value) for key, value in supersedes_fields.items()
        }

        # Exact retry first.
        for rid in self.actor_records.get(listener, []):
            rec = self.records[rid]
            if (
                rec["kind"] == "report"
                and rec["source_record"] == source_id
                and rec["details"] == payload
                and rec["supersedes"] == whole
                and rec["supersedes_fields"] == fields
            ):
                return rid

        # Out-of-order equivalent delivery: if requested field targets are
        # already superseded by exactly one semantically matching live report,
        # preserve the new provenance record but mark it non-current.
        equivalent_to = None
        if fields:
            field_index = self._field_index(listener)
            semantic_targets = set()
            redundant = True
            for target, names in fields.items():
                for name in names:
                    existing_id = field_index.get((target, name))
                    if existing_id is None:
                        redundant = False
                        break
                    existing = self.records[existing_id]
                    if existing["details"].get(name) != payload.get(name):
                        redundant = False
                        break
                    semantic_targets.add(existing_id)
                if not redundant:
                    break
            if redundant and len(semantic_targets) == 1:
                candidate = self.records[next(iter(semantic_targets))]
                if candidate["actor"] == listener and candidate["fact_id"] == source["fact_id"]:
                    equivalent_to = candidate["id"]

        if equivalent_to is None:
            whole, fields = self._validate_correction(
                listener, source["fact_id"], whole, fields
            )

        rid = self._new_id("report")
        self.records[rid] = {
            "id": rid,
            "kind": "report",
            "actor": listener,
            "fact_id": source["fact_id"],
            "details": payload,
            "source_actor": speaker,
            "source_record": source_id,
            "provenance": [*source["provenance"], listener],
            "supersedes": whole,
            "supersedes_fields": fields,
            "equivalent_to": equivalent_to,
        }
        self.actor_records.setdefault(listener, []).append(rid)
        return rid

    def view(self, actor: str, *, current_only: bool = False) -> list[dict[str, Any]]:
        whole_index = self._whole_index(actor)
        field_index = self._field_index(actor)
        output = []
        for rid in self.actor_records.get(actor, []):
            rec = self.records[rid]
            current = rid not in whole_index and rec["equivalent_to"] is None
            hidden = {
                field: replacement
                for (target, field), replacement in field_index.items()
                if target == rid
            }
            current_details = {
                key: deepcopy(value)
                for key, value in rec["details"].items()
                if key not in hidden
            }
            if current and not current_details:
                current = False

            item = {
                "id": rid,
                "kind": rec["kind"],
                "details": current_details if current_only else deepcopy(rec["details"]),
                "current_details": current_details,
                "current": current,
                "superseded_by": whole_index.get(rid),
                "superseded_fields": hidden,
                "equivalent_to": rec["equivalent_to"],
                "source_actor": rec["source_actor"],
                "source_record": rec["source_record"],
            }
            if not current_only or current:
                if current_only:
                    item["details"] = current_details
                output.append(item)
        return output

    def snapshot(self) -> dict[str, Any]:
        return _copy(
            {
                "version": self.SNAPSHOT_VERSION,
                "counter": self.counter,
                "records": self.records,
                "actor_records": self.actor_records,
            }
        )

    @classmethod
    def restore(cls, snapshot: Mapping[str, Any]) -> "DiyCorrectionWorld":
        data = _copy(dict(snapshot))
        if data.get("version") != cls.SNAPSHOT_VERSION:
            raise DiyCorrectionError("unsupported snapshot")

        world = cls()
        world.counter = data["counter"]
        world.records = data["records"]
        world.actor_records = data["actor_records"]

        indexed = {
            rid
            for ids in world.actor_records.values()
            for rid in ids
        }
        if indexed != set(world.records):
            raise DiyCorrectionError("corrupt actor record index")

        for actor, ids in world.actor_records.items():
            world._whole_index(actor)
            world._field_index(actor)
            for rid in ids:
                rec = world.records[rid]
                if rec["actor"] != actor:
                    raise DiyCorrectionError("actor mismatch")
                eq = rec.get("equivalent_to")
                if eq is not None:
                    if rec["kind"] != "report":
                        raise DiyCorrectionError("equivalent marker only valid on reports")
                    target = world._get(eq)
                    if target.get("equivalent_to") is not None:
                        raise DiyCorrectionError("equivalent markers cannot chain")
                    if (
                        target["actor"] != actor
                        or target["fact_id"] != rec["fact_id"]
                    ):
                        raise DiyCorrectionError("equivalent actor/fact mismatch")
                    if target["details"] != rec["details"]:
                        raise DiyCorrectionError("equivalent payload mismatch")

        return world
