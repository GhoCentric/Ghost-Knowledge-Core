from __future__ import annotations

import ast
from copy import deepcopy
import math
from pathlib import Path
import re
from time import perf_counter_ns
from typing import Any, Callable, Mapping

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from research.split_cost_validation import build_valid_world, light_restore, strict_verify


ROOT = Path(__file__).resolve().parents[1]

REQUIRED_SNAPSHOT_KEYS = {
    "snapshot_version",
    "facts",
    "records",
    "actor_records",
    "obs_counter",
    "report_counter",
}
REQUIRED_FACT_KEYS = {"subject", "predicate", "value", "metadata"}
REQUIRED_RECORD_KEYS = {
    "kind",
    "actor",
    "details",
    "source_record",
    "source_actor",
    "fact_ref",
    "supersedes",
    "supersedes_fields",
    "equivalent_to",
}


class CredibleValidationError(ValueError):
    pass


def _require_id(value: Any) -> None:
    if not isinstance(value, str) or not value.strip():
        raise CredibleValidationError("invalid id")


def _require_json(value: Any) -> None:
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise CredibleValidationError("non-finite float")
        return
    if isinstance(value, list):
        for item in value:
            _require_json(item)
        return
    if isinstance(value, Mapping):
        for key, item in value.items():
            if not isinstance(key, str):
                raise CredibleValidationError("non-string key")
            _require_json(item)
        return
    raise CredibleValidationError("non-json value")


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


def credible_validate(snapshot: Mapping[str, Any]) -> None:
    if not isinstance(snapshot, Mapping):
        raise CredibleValidationError("snapshot mapping")
    if set(snapshot) != REQUIRED_SNAPSHOT_KEYS:
        raise CredibleValidationError("snapshot shape")
    if snapshot["snapshot_version"] != KnowledgeWorld.SNAPSHOT_VERSION:
        raise CredibleValidationError("snapshot version")

    facts = snapshot["facts"]
    records = snapshot["records"]
    actor_records = snapshot["actor_records"]

    if not isinstance(facts, Mapping):
        raise CredibleValidationError("facts mapping")
    if not isinstance(records, Mapping):
        raise CredibleValidationError("records mapping")
    if not isinstance(actor_records, Mapping):
        raise CredibleValidationError("actor index mapping")
    if not isinstance(snapshot["obs_counter"], int) or snapshot["obs_counter"] < 0:
        raise CredibleValidationError("obs counter")
    if not isinstance(snapshot["report_counter"], int) or snapshot["report_counter"] < 0:
        raise CredibleValidationError("report counter")

    owners: dict[str, int] = {}
    for actor, ids in actor_records.items():
        _require_id(actor)
        if not isinstance(ids, list) or len(ids) != len(set(ids)):
            raise CredibleValidationError("actor index list")
        for record_id in ids:
            if record_id not in records:
                raise CredibleValidationError("actor index missing record")
            record = records[record_id]
            if not isinstance(record, Mapping) or record.get("actor") != actor:
                raise CredibleValidationError("actor ownership")
            owners[record_id] = owners.get(record_id, 0) + 1

    for fact_id, fact in facts.items():
        _require_id(fact_id)
        if not isinstance(fact, Mapping) or set(fact) != REQUIRED_FACT_KEYS:
            raise CredibleValidationError("fact shape")
        _require_id(fact["subject"])
        _require_id(fact["predicate"])
        if not isinstance(fact["metadata"], Mapping):
            raise CredibleValidationError("fact metadata")
        _require_json(fact["value"])
        _require_json(fact["metadata"])

    max_obs = 0
    max_report = 0

    for record_id, record in records.items():
        if owners.get(record_id) != 1:
            raise CredibleValidationError("record ownership count")
        if not isinstance(record, Mapping) or set(record) != REQUIRED_RECORD_KEYS:
            raise CredibleValidationError("record shape")

        kind = record["kind"]
        if kind not in {"observation", "report"}:
            raise CredibleValidationError("record kind")

        pattern = r"obs_(\d{6})" if kind == "observation" else r"rep_(\d{6})"
        match = re.fullmatch(pattern, record_id)
        if match is None:
            raise CredibleValidationError("record id kind")
        number = int(match.group(1))
        if kind == "observation":
            max_obs = max(max_obs, number)
        else:
            max_report = max(max_report, number)

        if record["fact_ref"] not in facts:
            raise CredibleValidationError("missing fact")
        _require_id(record["actor"])

        details = record["details"]
        if not isinstance(details, Mapping) or not details:
            raise CredibleValidationError("record details")
        _require_json(details)

        supersedes = record["supersedes"]
        if not isinstance(supersedes, list) or len(supersedes) != len(set(supersedes)):
            raise CredibleValidationError("whole supersession shape")

        field_map = record["supersedes_fields"]
        if not isinstance(field_map, Mapping):
            raise CredibleValidationError("field supersession shape")
        for target_id, fields in field_map.items():
            _require_id(target_id)
            if not isinstance(fields, list) or not fields or len(fields) != len(set(fields)):
                raise CredibleValidationError("field list")
            for field in fields:
                _require_id(field)

        equivalent_to = record["equivalent_to"]
        if equivalent_to is not None:
            _require_id(equivalent_to)
            if kind != "report":
                raise CredibleValidationError("equivalent observation")
            if equivalent_to == record_id or equivalent_to not in records:
                raise CredibleValidationError("equivalent target")
            target = records[equivalent_to]
            if target.get("actor") != record["actor"] or target.get("fact_ref") != record["fact_ref"]:
                raise CredibleValidationError("equivalent lineage")
            if target.get("equivalent_to") is not None:
                raise CredibleValidationError("equivalent chain")
            if dict(target.get("details", {})) != dict(details):
                raise CredibleValidationError("equivalent payload")

        if kind == "observation":
            if record["source_record"] is not None or record["source_actor"] is not None:
                raise CredibleValidationError("observation provenance")
        else:
            source_id = record["source_record"]
            if source_id not in records:
                raise CredibleValidationError("missing source")
            source = records[source_id]
            if source.get("actor") != record["source_actor"]:
                raise CredibleValidationError("source actor")
            if source.get("fact_ref") != record["fact_ref"]:
                raise CredibleValidationError("source fact")
            if not _subset(details, source.get("details", {})):
                raise CredibleValidationError("invented report payload")

            seen: set[str] = set()
            current_id: str | None = source_id
            while current_id is not None:
                if current_id in seen:
                    raise CredibleValidationError("provenance cycle")
                seen.add(current_id)
                current = records.get(current_id)
                if not isinstance(current, Mapping):
                    raise CredibleValidationError("broken provenance")
                if current.get("actor") == record["actor"]:
                    raise CredibleValidationError("actor provenance cycle")
                current_id = current.get("source_record")

    whole_index: dict[str, str] = {}
    for replacement_id, record in records.items():
        for old_id in record["supersedes"]:
            if old_id not in records:
                raise CredibleValidationError("missing whole target")
            old = records[old_id]
            if old.get("actor") != record["actor"]:
                raise CredibleValidationError("whole actor boundary")
            if old.get("fact_ref") != record["fact_ref"]:
                raise CredibleValidationError("whole fact boundary")
            if old_id == replacement_id:
                raise CredibleValidationError("whole self")
            if old_id in whole_index:
                raise CredibleValidationError("whole duplicate replacement")
            whole_index[old_id] = replacement_id

    field_index: dict[tuple[str, str], str] = {}
    for replacement_id, record in records.items():
        for old_id, fields in record["supersedes_fields"].items():
            if old_id not in records:
                raise CredibleValidationError("missing field target")
            old = records[old_id]
            if old.get("actor") != record["actor"]:
                raise CredibleValidationError("field actor boundary")
            if old.get("fact_ref") != record["fact_ref"]:
                raise CredibleValidationError("field fact boundary")
            if old_id == replacement_id:
                raise CredibleValidationError("field self")
            if old_id in record["supersedes"]:
                raise CredibleValidationError("whole and partial same edge")
            if old_id in whole_index:
                raise CredibleValidationError("partial after whole")
            for field in fields:
                if field not in old.get("details", {}):
                    raise CredibleValidationError("missing target field")
                key = (old_id, field)
                if key in field_index:
                    raise CredibleValidationError("duplicate field replacement")
                field_index[key] = replacement_id

    for start_id in records:
        seen: set[str] = set()
        current_id = start_id
        while current_id in whole_index:
            if current_id in seen:
                raise CredibleValidationError("whole cycle")
            seen.add(current_id)
            current_id = whole_index[current_id]

    if snapshot["obs_counter"] != max_obs:
        raise CredibleValidationError("obs counter mismatch")
    if snapshot["report_counter"] != max_report:
        raise CredibleValidationError("report counter mismatch")


def _ids(
    snapshot: Mapping[str, Any],
    *,
    kind: str | None = None,
    actor: str | None = None,
    fact: str | None = None,
) -> list[str]:
    result = []
    for record_id, record in snapshot["records"].items():
        if kind is not None and record["kind"] != kind:
            continue
        if actor is not None and record["actor"] != actor:
            continue
        if fact is not None and record["fact_ref"] != fact:
            continue
        result.append(record_id)
    return result


def build_rich_snapshot(actor_count: int = 6) -> dict[str, Any]:
    world = build_valid_world(actor_count=actor_count)
    world.fact("other_fact", subject="npc", predicate="state", value="other")

    whole_old = world.observe("whole_actor", "incident", details={"tag": "old", "x": 1})
    world.observe(
        "whole_actor",
        "incident",
        details={"tag": "new", "x": 1},
        supersedes=[whole_old],
    )
    world.observe("whole_actor", "incident", details={"tag": "spare", "x": 1})

    world.observe("officer_correction", "other_fact", details={"state": "other"})

    for source_actor in ("eq_source_a", "eq_source_b", "eq_source_c"):
        obs = world.observe(source_actor, "incident", details={"shirt": "blue"})
        world.report(source_actor, "equiv_actor", obs, details={"shirt": "blue"})

    other_obs = world.observe("eq_other_source", "other_fact", details={"state": "other"})
    world.report(
        "eq_other_source",
        "equiv_actor",
        other_obs,
        details={"state": "other"},
    )

    world.observe("officer_correction", "incident", details={"shirt": "navy"})
    cycle_observation = world.observe("cycle_origin", "incident", details={"cycle_probe": True})
    cycle_first = world.report("cycle_origin", "cycle_first", cycle_observation)
    world.report("cycle_first", "cycle_second", cycle_first)
    return world.snapshot()


def _first(snapshot: Mapping[str, Any], **kwargs: Any) -> str:
    return _ids(snapshot, **kwargs)[0]


def _existing_partial(snapshot: Mapping[str, Any]) -> tuple[str, str, str]:
    for replacement_id, record in snapshot["records"].items():
        if record["supersedes_fields"]:
            old_id = next(iter(record["supersedes_fields"]))
            field = record["supersedes_fields"][old_id][0]
            return old_id, replacement_id, field
    raise AssertionError("partial fixture missing")


def _existing_whole(snapshot: Mapping[str, Any]) -> tuple[str, str]:
    for replacement_id, record in snapshot["records"].items():
        if record["supersedes"]:
            return record["supersedes"][0], replacement_id
    raise AssertionError("whole fixture missing")


def m_actor_index_missing(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="observation")
    actor = snapshot["records"][rid]["actor"]
    snapshot["actor_records"][actor].remove(rid)


def m_actor_index_duplicate(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="observation")
    actor = snapshot["records"][rid]["actor"]
    snapshot["actor_records"][actor].append(rid)


def m_actor_index_wrong_owner(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="observation")
    actor = snapshot["records"][rid]["actor"]
    snapshot["actor_records"][actor].remove(rid)
    snapshot["actor_records"].setdefault("wrong_owner", []).append(rid)


def m_record_extra_field(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    snapshot["records"][rid]["extra"] = True


def m_record_bad_kind(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    snapshot["records"][rid]["kind"] = "message"


def m_record_id_kind_mismatch(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    record = snapshot["records"].pop(rid)
    actor = record["actor"]
    new_id = "obs_999999"
    snapshot["records"][new_id] = record
    index = snapshot["actor_records"][actor]
    index[index.index(rid)] = new_id


def m_record_missing_fact(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    snapshot["records"][rid]["fact_ref"] = "missing_fact"


def m_record_empty_details(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="observation")
    snapshot["records"][rid]["details"] = {}


def m_record_non_json(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="observation")
    snapshot["records"][rid]["details"]["bad"] = float("nan")


def m_observation_source_record(snapshot: dict[str, Any]) -> None:
    obs = _first(snapshot, kind="observation")
    report = _first(snapshot, kind="report")
    snapshot["records"][obs]["source_record"] = report


def m_observation_source_actor(snapshot: dict[str, Any]) -> None:
    obs = _first(snapshot, kind="observation")
    snapshot["records"][obs]["source_actor"] = "someone"


def m_report_missing_source(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    snapshot["records"][rid]["source_record"] = "missing_record"


def m_report_source_actor(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    snapshot["records"][rid]["source_actor"] = "wrong_actor"


def m_report_fact_lineage(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    snapshot["records"][rid]["fact_ref"] = "other_fact"


def m_report_payload_invention(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    snapshot["records"][rid]["details"]["invented"] = True


def m_provenance_cycle(snapshot: dict[str, Any]) -> None:
    first, = _ids(snapshot, kind="report", actor="cycle_first", fact="incident")
    second, = _ids(snapshot, kind="report", actor="cycle_second", fact="incident")
    records = snapshot["records"]
    assert records[second]["source_record"] == first
    assert records[second]["details"] == records[first]["details"]
    snapshot["records"][first]["source_record"] = second
    snapshot["records"][first]["source_actor"] = snapshot["records"][second]["actor"]


def m_whole_nonlist(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="observation", actor="whole_actor")
    snapshot["records"][rid]["supersedes"] = "bad"


def m_whole_duplicate_in_list(snapshot: dict[str, Any]) -> None:
    old, replacement = _existing_whole(snapshot)
    snapshot["records"][replacement]["supersedes"] = [old, old]


def m_whole_missing_target(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="observation", actor="whole_actor")
    snapshot["records"][rid]["supersedes"] = ["missing"]


def m_whole_cross_actor(snapshot: dict[str, Any]) -> None:
    replacement = _ids(snapshot, kind="observation", actor="whole_actor")[-1]
    foreign = _first(snapshot, kind="observation", actor="witness")
    snapshot["records"][replacement]["supersedes"] = [foreign]


def m_whole_cross_fact(snapshot: dict[str, Any]) -> None:
    replacement = _ids(snapshot, kind="observation", actor="officer_correction", fact="incident")[-1]
    foreign = _first(snapshot, kind="observation", actor="officer_correction", fact="other_fact")
    snapshot["records"][replacement]["supersedes"] = [foreign]


def m_whole_self(snapshot: dict[str, Any]) -> None:
    rid = _ids(snapshot, kind="observation", actor="whole_actor")[-1]
    snapshot["records"][rid]["supersedes"] = [rid]


def m_whole_duplicate_replacement(snapshot: dict[str, Any]) -> None:
    old, _ = _existing_whole(snapshot)
    spare = _ids(snapshot, kind="observation", actor="whole_actor")[-1]
    snapshot["records"][spare]["supersedes"] = [old]


def m_whole_cycle(snapshot: dict[str, Any]) -> None:
    old, replacement = _existing_whole(snapshot)
    snapshot["records"][old]["supersedes"] = [replacement]


def m_field_nonmapping(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    snapshot["records"][rid]["supersedes_fields"] = []


def m_field_empty_list(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    snapshot["records"][rid]["supersedes_fields"] = {_first(snapshot, kind="observation"): []}


def m_field_duplicate_list(snapshot: dict[str, Any]) -> None:
    old, replacement, field = _existing_partial(snapshot)
    snapshot["records"][replacement]["supersedes_fields"] = {old: [field, field]}


def m_field_missing_target(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    snapshot["records"][rid]["supersedes_fields"] = {"missing": ["shirt"]}


def m_field_cross_actor(snapshot: dict[str, Any]) -> None:
    replacement = _ids(snapshot, actor="officer_correction", fact="incident")[-1]
    foreign = _first(snapshot, actor="witness", fact="incident")
    snapshot["records"][replacement]["supersedes_fields"] = {foreign: ["shirt"]}


def m_field_cross_fact(snapshot: dict[str, Any]) -> None:
    replacement = _ids(snapshot, actor="officer_correction", fact="incident")[-1]
    foreign = _first(snapshot, actor="officer_correction", fact="other_fact")
    snapshot["records"][replacement]["supersedes_fields"] = {foreign: ["state"]}


def m_field_self(snapshot: dict[str, Any]) -> None:
    replacement = _ids(snapshot, actor="officer_correction", fact="incident")[-1]
    snapshot["records"][replacement]["supersedes_fields"] = {replacement: ["shirt"]}


def m_field_full_and_partial(snapshot: dict[str, Any]) -> None:
    old, replacement = _existing_whole(snapshot)
    snapshot["records"][replacement]["supersedes_fields"] = {old: ["tag"]}


def m_field_after_full(snapshot: dict[str, Any]) -> None:
    old, _ = _existing_whole(snapshot)
    spare = _ids(snapshot, kind="observation", actor="whole_actor")[-1]
    snapshot["records"][spare]["supersedes_fields"] = {old: ["tag"]}


def m_field_missing_field(snapshot: dict[str, Any]) -> None:
    old, replacement, _ = _existing_partial(snapshot)
    snapshot["records"][replacement]["supersedes_fields"] = {old: ["not_present"]}


def m_field_duplicate_replacement(snapshot: dict[str, Any]) -> None:
    old, _, field = _existing_partial(snapshot)
    spare = _ids(snapshot, actor="officer_correction", fact="incident")[-1]
    snapshot["records"][spare]["supersedes_fields"] = {old: [field]}


def m_equiv_on_observation(snapshot: dict[str, Any]) -> None:
    obs = _first(snapshot, kind="observation")
    target = _first(snapshot, kind="report")
    snapshot["records"][obs]["equivalent_to"] = target


def m_equiv_missing(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    snapshot["records"][rid]["equivalent_to"] = "missing"


def m_equiv_self(snapshot: dict[str, Any]) -> None:
    rid = _first(snapshot, kind="report")
    snapshot["records"][rid]["equivalent_to"] = rid


def m_equiv_cross_actor(snapshot: dict[str, Any]) -> None:
    candidate = _ids(snapshot, kind="report", actor="equiv_actor", fact="incident")[0]
    target = _first(snapshot, kind="report", actor="dispatch", fact="incident")
    snapshot["records"][candidate]["equivalent_to"] = target


def m_equiv_cross_fact(snapshot: dict[str, Any]) -> None:
    incident = _ids(snapshot, kind="report", actor="equiv_actor", fact="incident")[0]
    other = _first(snapshot, kind="report", actor="equiv_actor", fact="other_fact")
    snapshot["records"][incident]["equivalent_to"] = other


def m_equiv_chain(snapshot: dict[str, Any]) -> None:
    reports = _ids(snapshot, kind="report", actor="equiv_actor", fact="incident")
    snapshot["records"][reports[1]]["equivalent_to"] = reports[0]
    snapshot["records"][reports[2]]["equivalent_to"] = reports[1]


def m_equiv_payload(snapshot: dict[str, Any]) -> None:
    reports = _ids(snapshot, kind="report", actor="equiv_actor", fact="incident")
    snapshot["records"][reports[1]]["equivalent_to"] = reports[0]
    snapshot["records"][reports[1]]["details"] = {"shirt": "gray"}


def m_obs_counter(snapshot: dict[str, Any]) -> None:
    snapshot["obs_counter"] += 1


def m_report_counter(snapshot: dict[str, Any]) -> None:
    snapshot["report_counter"] += 1


def m_fact_extra_field(snapshot: dict[str, Any]) -> None:
    snapshot["facts"]["incident"]["extra"] = True


def m_fact_bad_metadata(snapshot: dict[str, Any]) -> None:
    snapshot["facts"]["incident"]["metadata"] = []


def m_fact_non_json(snapshot: dict[str, Any]) -> None:
    snapshot["facts"]["incident"]["value"] = float("inf")


MUTATIONS: tuple[tuple[str, str, Callable[[dict[str, Any]], None]], ...] = (
    ("actor_index_missing", "ownership", m_actor_index_missing),
    ("actor_index_duplicate", "ownership", m_actor_index_duplicate),
    ("actor_index_wrong_owner", "ownership", m_actor_index_wrong_owner),
    ("record_extra_field", "schema", m_record_extra_field),
    ("record_bad_kind", "schema", m_record_bad_kind),
    ("record_id_kind_mismatch", "schema", m_record_id_kind_mismatch),
    ("record_missing_fact", "lineage", m_record_missing_fact),
    ("record_empty_details", "schema", m_record_empty_details),
    ("record_non_json", "json_safety", m_record_non_json),
    ("observation_source_record", "provenance", m_observation_source_record),
    ("observation_source_actor", "provenance", m_observation_source_actor),
    ("report_missing_source", "provenance", m_report_missing_source),
    ("report_source_actor", "provenance", m_report_source_actor),
    ("report_fact_lineage", "lineage", m_report_fact_lineage),
    ("report_payload_invention", "information_flow", m_report_payload_invention),
    ("provenance_cycle", "provenance", m_provenance_cycle),
    ("whole_nonlist", "supersession", m_whole_nonlist),
    ("whole_duplicate_in_list", "supersession", m_whole_duplicate_in_list),
    ("whole_missing_target", "supersession", m_whole_missing_target),
    ("whole_cross_actor", "ownership", m_whole_cross_actor),
    ("whole_cross_fact", "lineage", m_whole_cross_fact),
    ("whole_self", "supersession", m_whole_self),
    ("whole_duplicate_replacement", "supersession", m_whole_duplicate_replacement),
    ("whole_cycle", "supersession", m_whole_cycle),
    ("field_nonmapping", "supersession", m_field_nonmapping),
    ("field_empty_list", "supersession", m_field_empty_list),
    ("field_duplicate_list", "supersession", m_field_duplicate_list),
    ("field_missing_target", "supersession", m_field_missing_target),
    ("field_cross_actor", "ownership", m_field_cross_actor),
    ("field_cross_fact", "lineage", m_field_cross_fact),
    ("field_self", "supersession", m_field_self),
    ("field_full_and_partial", "supersession", m_field_full_and_partial),
    ("field_after_full", "supersession", m_field_after_full),
    ("field_missing_field", "supersession", m_field_missing_field),
    ("field_duplicate_replacement", "supersession", m_field_duplicate_replacement),
    ("equiv_on_observation", "equivalence", m_equiv_on_observation),
    ("equiv_missing", "equivalence", m_equiv_missing),
    ("equiv_self", "equivalence", m_equiv_self),
    ("equiv_cross_actor", "ownership", m_equiv_cross_actor),
    ("equiv_cross_fact", "lineage", m_equiv_cross_fact),
    ("equiv_chain", "equivalence", m_equiv_chain),
    ("equiv_payload", "equivalence", m_equiv_payload),
    ("obs_counter", "persistence", m_obs_counter),
    ("report_counter", "persistence", m_report_counter),
    ("fact_extra_field", "schema", m_fact_extra_field),
    ("fact_bad_metadata", "schema", m_fact_bad_metadata),
    ("fact_non_json", "json_safety", m_fact_non_json),
)


def _basic_detects(snapshot: dict[str, Any]) -> bool:
    try:
        light_restore(snapshot)
    except (KnowledgeError, KeyError, TypeError, ValueError):
        return True
    return False


def _credible_detects(snapshot: dict[str, Any]) -> bool:
    try:
        credible_validate(snapshot)
    except (CredibleValidationError, KeyError, TypeError, ValueError):
        return True
    return False


def _ghost_detects(snapshot: dict[str, Any]) -> bool:
    try:
        world = light_restore(snapshot)
        strict_verify(world)
    except (KnowledgeError, KeyError, TypeError, ValueError):
        return True
    return False


def valid_corpus() -> list[dict[str, Any]]:
    snapshots = [
        build_valid_world(actor_count=count).snapshot()
        for count in (0, 1, 2, 8, 32, 128)
    ]
    snapshots.append(build_rich_snapshot(6))
    return snapshots


def false_positive_matrix() -> dict[str, Any]:
    rows = []
    for index, snapshot in enumerate(valid_corpus()):
        rows.append(
            {
                "case": index,
                "basic_rejected": _basic_detects(snapshot),
                "credible_rejected": _credible_detects(snapshot),
                "ghost_rejected": _ghost_detects(snapshot),
            }
        )
    return {
        "rows": rows,
        "basic_false_positives": sum(row["basic_rejected"] for row in rows),
        "credible_false_positives": sum(row["credible_rejected"] for row in rows),
        "ghost_false_positives": sum(row["ghost_rejected"] for row in rows),
    }


def detection_matrix() -> list[dict[str, Any]]:
    base = build_rich_snapshot()
    rows = []
    for name, category, mutate in MUTATIONS:
        snapshot = deepcopy(base)
        mutate(snapshot)
        rows.append(
            {
                "fault": name,
                "category": category,
                "basic_detected": _basic_detects(snapshot),
                "credible_detected": _credible_detects(snapshot),
                "ghost_detected": _ghost_detects(snapshot),
            }
        )
    return rows


def _median_ns(values: list[int]) -> int:
    values = sorted(values)
    return values[len(values) // 2]


def latency_probe(actor_count: int, repetitions: int = 11) -> dict[str, Any]:
    snapshot = build_valid_world(actor_count=actor_count).snapshot()
    world = light_restore(snapshot)

    basic_samples = []
    credible_samples = []
    ghost_samples = []

    for _ in range(repetitions):
        start = perf_counter_ns()
        light_restore(snapshot)
        basic_samples.append(perf_counter_ns() - start)

        start = perf_counter_ns()
        credible_validate(snapshot)
        credible_samples.append(perf_counter_ns() - start)

        start = perf_counter_ns()
        strict_verify(world)
        ghost_samples.append(perf_counter_ns() - start)

    return {
        "actor_count": actor_count,
        "repetitions": repetitions,
        "basic_median_ns": _median_ns(basic_samples),
        "credible_median_ns": _median_ns(credible_samples),
        "ghost_strict_median_ns": _median_ns(ghost_samples),
    }


def _function_metrics(path: Path, function_names: set[str]) -> dict[str, int]:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    statements = 0
    decisions = 0
    line_numbers: set[int] = set()

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in function_names:
            body_nodes = list(ast.walk(node))
            statements += sum(isinstance(item, ast.stmt) for item in body_nodes)
            decisions += sum(
                isinstance(item, (ast.If, ast.For, ast.While, ast.Try, ast.BoolOp, ast.comprehension))
                for item in body_nodes
            )
            for line in range(node.lineno, node.end_lineno + 1):
                line_numbers.add(line)

    source_lines = source.splitlines()
    nonblank = sum(
        bool(source_lines[line - 1].strip())
        and not source_lines[line - 1].lstrip().startswith("#")
        for line in sorted(line_numbers)
    )
    return {
        "ast_statements": statements,
        "decision_nodes": decisions,
        "nonblank_noncomment_lines": nonblank,
    }


def validator_metrics() -> dict[str, Any]:
    return {
        "basic": _function_metrics(
            ROOT / "research" / "split_cost_validation.py",
            {"light_restore"},
        ),
        "credible": _function_metrics(
            ROOT / "research" / "credible_validator_benchmark.py",
            {"_require_id", "_require_json", "_subset", "credible_validate"},
        ),
        "ghost_strict": _function_metrics(
            ROOT / "ghost_knowledge" / "core.py",
            {
                "_require_json_value",
                "_is_subset",
                "_provenance_actors",
                "_validate_restored_state",
                "_require_id",
            },
        ),
    }


def build_result() -> dict[str, Any]:
    rows = detection_matrix()
    false_positives = false_positive_matrix()

    totals = {}
    for key in ("basic", "credible", "ghost"):
        field = f"{key}_detected"
        totals[key] = sum(row[field] for row in rows)

    categories: dict[str, dict[str, int]] = {}
    for row in rows:
        category = row["category"]
        bucket = categories.setdefault(
            category,
            {"faults": 0, "basic": 0, "credible": 0, "ghost": 0},
        )
        bucket["faults"] += 1
        bucket["basic"] += int(row["basic_detected"])
        bucket["credible"] += int(row["credible_detected"])
        bucket["ghost"] += int(row["ghost_detected"])

    return {
        "experiment": "credible_validator_adversarial_benchmark_v1",
        "rules": [
            "The credible validator is independent research code and does not call Ghost validation helpers.",
            "The deterministic mutation corpus is derived from snapshot/state relationships, not copied test nodeids.",
            "Competitive outcomes never gate experiment completion.",
            "False positives are measured on valid snapshots.",
            "Latency is telemetry only.",
            "No production change is authorized.",
            "No aggregate winner is declared.",
        ],
        "fault_count": len(rows),
        "detection_totals": totals,
        "categories": categories,
        "rows": rows,
        "false_positives": false_positives,
        "validator_metrics": validator_metrics(),
        "latency": [
            latency_probe(10),
            latency_probe(100),
            latency_probe(1000),
        ],
        "winner": "NONE",
    }
