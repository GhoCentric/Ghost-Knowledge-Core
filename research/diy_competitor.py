"""Credible minimal DIY substitute for the Ghost Knowledge Core problem.

This is intentionally not production Ghost code. It models the kind of
straightforward dictionary/component implementation a competent game developer
could write without adopting Ghost.
"""

from __future__ import annotations

from copy import deepcopy
import json
from typing import Any, Mapping


class DiyError(ValueError):
    pass


def _json_copy(value: Any) -> Any:
    try:
        encoded = json.dumps(value, allow_nan=False, sort_keys=True)
    except (TypeError, ValueError) as exc:
        raise DiyError("value must be strict JSON") from exc
    return json.loads(encoded)


def _subset(candidate: Mapping[str, Any], source: Mapping[str, Any]) -> bool:
    for key, value in candidate.items():
        if key not in source:
            return False
        source_value = source[key]
        if isinstance(value, Mapping):
            if not isinstance(source_value, Mapping) or not _subset(value, source_value):
                return False
        elif value != source_value:
            return False
    return True


class DiyKnowledgeStore:
    """Small, idiomatic dictionary/list implementation."""

    SNAPSHOT_VERSION = 1

    def __init__(self) -> None:
        self._baseline: dict[str, dict[str, Any]] = {}
        self._records: dict[str, dict[str, Any]] = {}
        self._actor_records: dict[str, list[str]] = {}
        self._counter = 0

    def seed_baseline(self, actor: str, knowledge: Mapping[str, Any]) -> None:
        """Host-supplied role/cultural knowledge, separate from acquired events."""
        if not actor:
            raise DiyError("actor required")
        payload = _json_copy(dict(knowledge))
        self._baseline.setdefault(actor, {}).update(payload)

    def observe(
        self,
        actor: str,
        fact_id: str,
        details: Mapping[str, Any],
        *,
        supersedes: str | None = None,
    ) -> str:
        if not actor or not fact_id:
            raise DiyError("actor and fact_id required")
        payload = _json_copy(dict(details))
        if not payload:
            raise DiyError("details required")
        self._validate_supersedes(actor, fact_id, supersedes)
        return self._append(
            actor=actor,
            fact_id=fact_id,
            details=payload,
            source_id=None,
            provenance=[actor],
            supersedes=supersedes,
        )

    def report(
        self,
        speaker: str,
        listener: str,
        source_id: str,
        details: Mapping[str, Any] | None = None,
        *,
        supersedes: str | None = None,
    ) -> str:
        if source_id not in self._records:
            raise DiyError("unknown source")
        source = self._records[source_id]
        if source["actor"] != speaker:
            raise DiyError("speaker does not own source")
        if listener in source["provenance"]:
            raise DiyError("provenance cycle")
        payload = deepcopy(source["details"]) if details is None else _json_copy(dict(details))
        if not payload or not _subset(payload, source["details"]):
            raise DiyError("report invents information")
        self._validate_supersedes(listener, source["fact_id"], supersedes)

        for record_id in self._actor_records.get(listener, []):
            record = self._records[record_id]
            if (
                record["source_id"] == source_id
                and record["details"] == payload
                and record["supersedes"] == supersedes
            ):
                return record_id

        return self._append(
            actor=listener,
            fact_id=source["fact_id"],
            details=payload,
            source_id=source_id,
            provenance=[*source["provenance"], listener],
            supersedes=supersedes,
        )

    def view(self, actor: str) -> dict[str, Any]:
        superseded = {
            record["supersedes"]
            for record in self._records.values()
            if record["actor"] == actor and record["supersedes"] is not None
        }
        acquired = []
        for record_id in self._actor_records.get(actor, []):
            if record_id in superseded:
                continue
            record = self._records[record_id]
            acquired.append(
                {
                    "record_id": record_id,
                    "fact_id": record["fact_id"],
                    "details": deepcopy(record["details"]),
                    "source_id": record["source_id"],
                    "provenance": list(record["provenance"]),
                }
            )
        return {
            "actor": actor,
            "baseline": deepcopy(self._baseline.get(actor, {})),
            "acquired": acquired,
        }

    def snapshot(self) -> dict[str, Any]:
        return _json_copy(
            {
                "version": self.SNAPSHOT_VERSION,
                "baseline": self._baseline,
                "records": self._records,
                "actor_records": self._actor_records,
                "counter": self._counter,
            }
        )

    @classmethod
    def restore(cls, snapshot: Mapping[str, Any]) -> "DiyKnowledgeStore":
        data = _json_copy(dict(snapshot))
        if data.get("version") != cls.SNAPSHOT_VERSION:
            raise DiyError("unsupported snapshot")
        store = cls()
        store._baseline = data["baseline"]
        store._records = data["records"]
        store._actor_records = data["actor_records"]
        store._counter = data["counter"]
        indexed = {
            record_id
            for ids in store._actor_records.values()
            for record_id in ids
        }
        if set(store._records) != indexed:
            raise DiyError("corrupt record index")
        return store

    def _validate_supersedes(
        self, actor: str, fact_id: str, supersedes: str | None
    ) -> None:
        if supersedes is None:
            return
        if supersedes not in self._records:
            raise DiyError("unknown superseded record")
        old = self._records[supersedes]
        if old["actor"] != actor or old["fact_id"] != fact_id:
            raise DiyError("invalid supersession target")
        if any(record["supersedes"] == supersedes for record in self._records.values()):
            raise DiyError("record already superseded")

    def _append(
        self,
        *,
        actor: str,
        fact_id: str,
        details: dict[str, Any],
        source_id: str | None,
        provenance: list[str],
        supersedes: str | None,
    ) -> str:
        self._counter += 1
        record_id = f"r{self._counter:06d}"
        self._records[record_id] = {
            "actor": actor,
            "fact_id": fact_id,
            "details": details,
            "source_id": source_id,
            "provenance": provenance,
            "supersedes": supersedes,
        }
        self._actor_records.setdefault(actor, []).append(record_id)
        return record_id
