"""Incremental DIY burden curve for per-NPC knowledge plumbing.

Each stage inherits from the previous stage and adds only the smallest credible
mechanism needed for one new requirement.  Metrics are cumulative across the
inheritance chain so ordinary refactoring/reuse counts in DIY's favor.
"""

from __future__ import annotations

from copy import deepcopy
import json
from typing import Any, Mapping


class CurveError(ValueError):
    pass


def _copy(value: Any) -> Any:
    try:
        return json.loads(json.dumps(value, allow_nan=False, sort_keys=True))
    except (TypeError, ValueError) as exc:
        raise CurveError("strict JSON required") from exc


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


class Stage0Local:
    """Actor-local acquired knowledge only."""

    def __init__(self) -> None:
        self.records: dict[str, list[dict[str, Any]]] = {}

    def observe(self, actor: str, fact_id: str, details: Mapping[str, Any]) -> str:
        payload = _copy(dict(details))
        if not actor or not fact_id or not payload:
            raise CurveError("actor, fact and details required")
        record_id = f"r{sum(map(len, self.records.values())) + 1:06d}"
        self.records.setdefault(actor, []).append(
            {"id": record_id, "fact_id": fact_id, "details": payload}
        )
        return record_id

    def view(self, actor: str) -> list[dict[str, Any]]:
        return deepcopy(self.records.get(actor, []))


class Stage1Reports(Stage0Local):
    """Add explicit actor-to-actor transfer."""

    def _find(self, actor: str, record_id: str) -> dict[str, Any]:
        for record in self.records.get(actor, []):
            if record["id"] == record_id:
                return record
        raise CurveError("source not owned by speaker")

    def report(self, speaker: str, listener: str, record_id: str) -> str:
        source = self._find(speaker, record_id)
        return self.observe(listener, source["fact_id"], source["details"])


class Stage2SubsetGuard(Stage1Reports):
    """Allow partial reports but forbid invented information."""

    def report(
        self,
        speaker: str,
        listener: str,
        record_id: str,
        details: Mapping[str, Any] | None = None,
    ) -> str:
        source = self._find(speaker, record_id)
        payload = source["details"] if details is None else _copy(dict(details))
        if not payload or not _subset(payload, source["details"]):
            raise CurveError("report invents information")
        return self.observe(listener, source["fact_id"], payload)


class Stage3Provenance(Stage2SubsetGuard):
    """Track source record and immutable actor provenance."""

    def observe(self, actor: str, fact_id: str, details: Mapping[str, Any]) -> str:
        record_id = super().observe(actor, fact_id, details)
        record = self._find(actor, record_id)
        record["source_id"] = None
        record["provenance"] = [actor]
        return record_id

    def report(
        self,
        speaker: str,
        listener: str,
        record_id: str,
        details: Mapping[str, Any] | None = None,
    ) -> str:
        source = self._find(speaker, record_id)
        payload = source["details"] if details is None else _copy(dict(details))
        if not payload or not _subset(payload, source["details"]):
            raise CurveError("report invents information")
        new_id = Stage0Local.observe(self, listener, source["fact_id"], payload)
        record = self._find(listener, new_id)
        record["source_id"] = record_id
        record["provenance"] = [*source["provenance"], listener]
        return new_id


class Stage4RetryCycle(Stage3Provenance):
    """Add exact-delivery idempotence and provenance-cycle prevention."""

    def report(
        self,
        speaker: str,
        listener: str,
        record_id: str,
        details: Mapping[str, Any] | None = None,
    ) -> str:
        source = self._find(speaker, record_id)
        if listener in source["provenance"]:
            raise CurveError("provenance cycle")
        payload = source["details"] if details is None else _copy(dict(details))
        if not payload or not _subset(payload, source["details"]):
            raise CurveError("report invents information")
        for existing in self.records.get(listener, []):
            if (
                existing.get("source_id") == record_id
                and existing["details"] == payload
            ):
                return existing["id"]
        return super().report(speaker, listener, record_id, payload)


class Stage5WholeCorrection(Stage4RetryCycle):
    """Add explicit whole-record correction/supersession."""

    def _all_records(self):
        for actor_records in self.records.values():
            yield from actor_records

    def _validate_supersedes(
        self, actor: str, fact_id: str, supersedes: str | None
    ) -> None:
        if supersedes is None:
            return
        old = self._find(actor, supersedes)
        if old["fact_id"] != fact_id:
            raise CurveError("correction crosses fact lineage")
        if any(r.get("supersedes") == supersedes for r in self._all_records()):
            raise CurveError("record already superseded")

    def observe(
        self,
        actor: str,
        fact_id: str,
        details: Mapping[str, Any],
        *,
        supersedes: str | None = None,
    ) -> str:
        self._validate_supersedes(actor, fact_id, supersedes)
        record_id = Stage3Provenance.observe(self, actor, fact_id, details)
        self._find(actor, record_id)["supersedes"] = supersedes
        return record_id

    def report(
        self,
        speaker: str,
        listener: str,
        record_id: str,
        details: Mapping[str, Any] | None = None,
        *,
        supersedes: str | None = None,
    ) -> str:
        source = self._find(speaker, record_id)
        self._validate_supersedes(listener, source["fact_id"], supersedes)
        payload = source["details"] if details is None else _copy(dict(details))
        if listener in source["provenance"]:
            raise CurveError("provenance cycle")
        if not payload or not _subset(payload, source["details"]):
            raise CurveError("report invents information")
        for existing in self.records.get(listener, []):
            if (
                existing.get("source_id") == record_id
                and existing["details"] == payload
                and existing.get("supersedes") == supersedes
            ):
                return existing["id"]
        new_id = Stage3Provenance.report(self, speaker, listener, record_id, payload)
        self._find(listener, new_id)["supersedes"] = supersedes
        return new_id

    def view(self, actor: str) -> list[dict[str, Any]]:
        actor_records = self.records.get(actor, [])
        superseded = {r.get("supersedes") for r in actor_records if r.get("supersedes")}
        return deepcopy([r for r in actor_records if r["id"] not in superseded])


class Stage6DownstreamIsolation(Stage5WholeCorrection):
    """No new API: prove corrections remain actor-local until explicitly reported."""

    def correction_is_local(self, source_actor: str, downstream_actor: str) -> bool:
        source_current = self.view(source_actor)
        downstream_current = self.view(downstream_actor)
        return source_current != downstream_current


class Stage7Persistence(Stage6DownstreamIsolation):
    """Add strict JSON snapshot/restore."""

    SNAPSHOT_VERSION = 1

    def snapshot(self) -> dict[str, Any]:
        return _copy({"version": self.SNAPSHOT_VERSION, "records": self.records})

    @classmethod
    def restore(cls, snapshot: Mapping[str, Any]):
        data = _copy(dict(snapshot))
        if data.get("version") != cls.SNAPSHOT_VERSION:
            raise CurveError("unsupported snapshot")
        obj = cls()
        obj.records = data["records"]
        return obj


class Stage8PartialFields(Stage7Persistence):
    """Add named-field supersession without deleting historical records."""

    def observe_partial(
        self,
        actor: str,
        fact_id: str,
        details: Mapping[str, Any],
        *,
        target_id: str,
        fields: list[str],
    ) -> str:
        old = self._find(actor, target_id)
        if old["fact_id"] != fact_id:
            raise CurveError("partial correction crosses fact lineage")
        if not fields or any(field not in old["details"] for field in fields):
            raise CurveError("invalid partial correction fields")
        new_id = self.observe(actor, fact_id, details)
        self._find(actor, new_id)["supersedes_fields"] = {
            "target": target_id,
            "fields": list(fields),
        }
        return new_id

    def view(self, actor: str) -> list[dict[str, Any]]:
        current = Stage5WholeCorrection.view(self, actor)
        hidden: dict[str, set[str]] = {}
        for record in current:
            spec = record.get("supersedes_fields")
            if spec:
                hidden.setdefault(spec["target"], set()).update(spec["fields"])
        output = []
        for record in current:
            details = dict(record["details"])
            for field in hidden.get(record["id"], set()):
                details.pop(field, None)
            if details:
                item = deepcopy(record)
                item["details"] = details
                output.append(item)
        return output


class Stage9OutOfOrderEquivalent(Stage8PartialFields):
    """Add semantic-equivalence marker for late/out-of-order corrections."""

    def mark_equivalent(self, actor: str, record_id: str, equivalent_to: str) -> None:
        record = self._find(actor, record_id)
        target = self._find(actor, equivalent_to)
        if record["fact_id"] != target["fact_id"] or record["details"] != target["details"]:
            raise CurveError("records are not equivalent")
        record["equivalent_to"] = equivalent_to

    def view(self, actor: str) -> list[dict[str, Any]]:
        current = super().view(actor)
        equivalent_ids = {
            record.get("equivalent_to")
            for record in current
            if record.get("equivalent_to")
        }
        return [r for r in current if r["id"] not in equivalent_ids]


class Stage10BaselineNamespace(Stage9OutOfOrderEquivalent):
    """Add host-supplied baseline/world-role knowledge as a separate namespace."""

    def __init__(self) -> None:
        super().__init__()
        self.baseline: dict[str, dict[str, Any]] = {}

    def seed_baseline(self, actor: str, knowledge: Mapping[str, Any]) -> None:
        self.baseline.setdefault(actor, {}).update(_copy(dict(knowledge)))

    def full_view(self, actor: str) -> dict[str, Any]:
        return {
            "baseline": deepcopy(self.baseline.get(actor, {})),
            "acquired": super().view(actor),
        }

    def snapshot(self) -> dict[str, Any]:
        data = super().snapshot()
        data["baseline"] = _copy(self.baseline)
        return data

    @classmethod
    def restore(cls, snapshot: Mapping[str, Any]):
        data = _copy(dict(snapshot))
        if data.get("version") != cls.SNAPSHOT_VERSION:
            raise CurveError("unsupported snapshot")
        obj = cls()
        obj.records = data["records"]
        obj.baseline = data.get("baseline", {})
        return obj


STAGES = [
    Stage0Local,
    Stage1Reports,
    Stage2SubsetGuard,
    Stage3Provenance,
    Stage4RetryCycle,
    Stage5WholeCorrection,
    Stage6DownstreamIsolation,
    Stage7Persistence,
    Stage8PartialFields,
    Stage9OutOfOrderEquivalent,
    Stage10BaselineNamespace,
]
