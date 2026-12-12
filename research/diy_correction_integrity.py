"""Integrity-hardened DIY correction candidate.

This candidate deliberately targets substantive current-state correction
semantics only. It does not chase Ghost's exact error strings, record-number
scheme, or legacy snapshot migration.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping

from research.diy_correction_parity import (
    DiyCorrectionError,
    DiyCorrectionWorld,
    _copy,
    _subset,
)


class DiyCorrectionIntegrityWorld(DiyCorrectionWorld):
    """DIY candidate with explicit fail-closed correction graph validation."""

    @staticmethod
    def _normalize_correction_args(
        supersedes: list[str] | None,
        supersedes_fields: Mapping[str, list[str]] | None,
    ) -> tuple[list[str], dict[str, list[str]]]:
        if supersedes is None:
            whole: list[str] = []
        elif not isinstance(supersedes, list):
            raise DiyCorrectionError("supersedes must be a list")
        else:
            whole = list(supersedes)

        if len(whole) != len(set(whole)):
            raise DiyCorrectionError("duplicate whole supersession target")

        if supersedes_fields is None:
            fields: dict[str, list[str]] = {}
        elif not isinstance(supersedes_fields, Mapping):
            raise DiyCorrectionError("supersedes_fields must be a mapping")
        else:
            fields = {}
            for target, names in supersedes_fields.items():
                if not isinstance(names, list) or not names:
                    raise DiyCorrectionError("field supersession values must be non-empty lists")
                if len(names) != len(set(names)):
                    raise DiyCorrectionError("duplicate field")
                fields[target] = list(names)

        if set(whole) & set(fields):
            raise DiyCorrectionError("target cannot be fully and partially superseded")

        return whole, fields

    def _whole_index(self, actor: str) -> dict[str, str]:
        index: dict[str, str] = {}
        edges: dict[str, list[str]] = {}

        for rid in self.actor_records.get(actor, []):
            record = self._get(rid)
            supersedes = record.get("supersedes")
            if not isinstance(supersedes, list):
                raise DiyCorrectionError("supersedes must be a list")
            if len(supersedes) != len(set(supersedes)):
                raise DiyCorrectionError("duplicate whole supersession target")

            edges[rid] = []
            for target in supersedes:
                if target == rid:
                    raise DiyCorrectionError("record cannot supersede itself")
                old = self._get(target)
                if old["actor"] != actor:
                    raise DiyCorrectionError("supersession actor mismatch")
                if old["fact_id"] != record["fact_id"]:
                    raise DiyCorrectionError("supersession fact lineage mismatch")
                if target in index:
                    raise DiyCorrectionError("record superseded more than once")
                index[target] = rid
                edges[rid].append(target)

        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(rid: str) -> None:
            if rid in visiting:
                raise DiyCorrectionError("cyclic supersession")
            if rid in visited:
                return
            visiting.add(rid)
            for target in edges.get(rid, []):
                if target in edges:
                    visit(target)
            visiting.remove(rid)
            visited.add(rid)

        for rid in edges:
            visit(rid)

        return index

    def _validate_equivalent_marker(
        self,
        actor: str,
        record: Mapping[str, Any],
    ) -> str | None:
        eq = record.get("equivalent_to")
        if eq is None:
            return None
        if record["kind"] != "report":
            raise DiyCorrectionError("equivalent marker only valid on reports")

        target = self._get(eq)
        if target.get("equivalent_to") is not None:
            raise DiyCorrectionError("equivalent markers cannot chain")
        if target["actor"] != actor or target["fact_id"] != record["fact_id"]:
            raise DiyCorrectionError("equivalent actor/fact mismatch")
        if target["details"] != record["details"]:
            raise DiyCorrectionError("equivalent payload mismatch")
        return eq

    def _field_index(self, actor: str) -> dict[tuple[str, str], str]:
        whole_index = self._whole_index(actor)
        index: dict[tuple[str, str], str] = {}

        for rid in self.actor_records.get(actor, []):
            record = self._get(rid)
            fields = record.get("supersedes_fields")
            if not isinstance(fields, Mapping):
                raise DiyCorrectionError("supersedes_fields must be a mapping")

            if self._validate_equivalent_marker(actor, record) is not None:
                continue

            whole_targets = record.get("supersedes", [])
            if set(whole_targets) & set(fields):
                raise DiyCorrectionError("target cannot be fully and partially superseded")

            for target, names in fields.items():
                if not isinstance(names, list) or not names:
                    raise DiyCorrectionError("field supersession values must be non-empty lists")
                if len(names) != len(set(names)):
                    raise DiyCorrectionError("duplicate field")
                if target == rid:
                    raise DiyCorrectionError("record cannot partially supersede itself")

                old = self._get(target)
                if old["actor"] != actor:
                    raise DiyCorrectionError("field supersession actor mismatch")
                if old["fact_id"] != record["fact_id"]:
                    raise DiyCorrectionError("field supersession fact lineage mismatch")
                if target in whole_index:
                    raise DiyCorrectionError("fully superseded target cannot receive field supersession")

                for field in names:
                    if field not in old["details"]:
                        raise DiyCorrectionError("field missing from target")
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
        whole, fields = self._normalize_correction_args(
            supersedes,
            supersedes_fields,
        )

        whole_index = self._whole_index(actor)
        field_index = self._field_index(actor)

        for target in whole:
            old = self._owned(actor, target)
            if old["fact_id"] != fact_id:
                raise DiyCorrectionError("fact lineage mismatch")
            if target in whole_index:
                raise DiyCorrectionError("already superseded")

        for target, names in fields.items():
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

        whole, fields = self._normalize_correction_args(
            supersedes,
            supersedes_fields,
        )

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

        equivalent_to = None
        if fields:
            field_index = self._field_index(listener)
            semantic_targets: set[str] = set()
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
                if (
                    candidate["actor"] == listener
                    and candidate["fact_id"] == source["fact_id"]
                    and candidate.get("equivalent_to") is None
                    and candidate["details"] == payload
                ):
                    equivalent_to = candidate["id"]

        if equivalent_to is None:
            whole, fields = self._validate_correction(
                listener,
                source["fact_id"],
                whole,
                fields,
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

    @classmethod
    def restore(cls, snapshot: Mapping[str, Any]) -> "DiyCorrectionIntegrityWorld":
        data = _copy(dict(snapshot))
        if data.get("version") != cls.SNAPSHOT_VERSION:
            raise DiyCorrectionError("unsupported snapshot")

        world = cls()
        world.counter = data["counter"]
        world.records = data["records"]
        world.actor_records = data["actor_records"]

        if not isinstance(world.records, Mapping) or not isinstance(world.actor_records, Mapping):
            raise DiyCorrectionError("snapshot containers invalid")

        indexed = {
            rid
            for ids in world.actor_records.values()
            for rid in ids
        }
        if indexed != set(world.records):
            raise DiyCorrectionError("corrupt actor record index")

        for actor, ids in world.actor_records.items():
            if not isinstance(ids, list):
                raise DiyCorrectionError("actor record list invalid")

            world._whole_index(actor)
            world._field_index(actor)

            for rid in ids:
                rec = world._get(rid)
                if rec["actor"] != actor:
                    raise DiyCorrectionError("actor mismatch")

                world._validate_equivalent_marker(actor, rec)

        return world
