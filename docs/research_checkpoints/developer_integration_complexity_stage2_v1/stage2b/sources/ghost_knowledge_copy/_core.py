"""Isolated Cycle 2 closure candidate; static stdlib-only, not published."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import math
import re
from typing import Any, Dict, Mapping, Optional
from graphlib import TopologicalSorter, CycleError

def value_equal(a, b):
    """Fast built-in dispatch; retain the prior typed Mapping semantics."""
    t, u = type(a), type(b)
    if t is bool:
        return a is b
    if t is int or t is float:
        return (u is int or u is float) and a == b
    if a is None:
        return b is None
    if t is str and u is str:
        return a == b
    if t is dict and u is dict:
        if a.keys() != b.keys():
            return False
        for k, v in a.items():
            if not value_equal(v, b[k]):
                return False
        return True
    if t is list and u is list:
        if len(a) != len(b):
            return False
        for x, y in zip(a, b):
            if not value_equal(x, y):
                return False
        return True
    if isinstance(a, Mapping):
        return isinstance(b, Mapping) and a.keys() == b.keys() and all(value_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(value_equal(x, y) for x, y in zip(a, b))
    return isinstance(a, str) and isinstance(b, str) and a == b

TOP = {'snapshot_version', 'facts', 'records', 'actor_records', 'obs_counter', 'report_counter'}
FACT = {'subject', 'predicate', 'value', 'metadata'}
RECORD = {'kind', 'actor', 'details', 'source_record', 'source_actor', 'fact_ref',
          'supersedes', 'supersedes_fields', 'equivalent_to'}


def identifier(value):
    return isinstance(value, str) and bool(value.strip())


def id_list(value):
    return isinstance(value, list) and all(identifier(item) for item in value)


def record_shape(record):
    if not isinstance(record, dict) or set(record) != RECORD:
        return False
    if record['kind'] not in ('observation', 'report'):
        return False
    if not identifier(record['actor']) or not identifier(record['fact_ref']):
        return False
    if not isinstance(record['details'], dict) or not record['details']:
        return False
    if not id_list(record['supersedes']) or not isinstance(record['supersedes_fields'], dict):
        return False
    for target, fields in record['supersedes_fields'].items():
        if not identifier(target) or not id_list(fields) or not fields:
            return False
    if record['equivalent_to'] is not None and not identifier(record['equivalent_to']):
        return False
    if record['kind'] == 'observation':
        return record['source_record'] is None and record['source_actor'] is None
    return identifier(record['source_record']) and identifier(record['source_actor'])


def shape_issues(snapshot, expected_version):
    """Stable diagnostics; do not dereference record IDs or enforce chronology."""
    if not isinstance(snapshot, dict) or set(snapshot) != TOP:
        return ('envelope',)
    issues = []
    # Strict Python integer representation is specifically a prospective policy.
    if type(snapshot['snapshot_version']) is not int or snapshot['snapshot_version'] != expected_version:
        issues.append('version')
    for key in ('obs_counter', 'report_counter'):
        if type(snapshot[key]) is not int or snapshot[key] < 0:
            issues.append(key)
    for key in ('facts', 'records', 'actor_records'):
        if not isinstance(snapshot[key], dict):
            issues.append(key)
    if any(key in issues for key in ('facts', 'records', 'actor_records')):
        return tuple(sorted(issues))
    for fid, fact in snapshot['facts'].items():
        if (not identifier(fid) or not isinstance(fact, dict) or set(fact) != FACT
                or not identifier(fact['subject']) or not identifier(fact['predicate'])
                or not isinstance(fact['metadata'], dict)):
            issues.append('fact:' + str(fid))
    for rid, record in snapshot['records'].items():
        if not identifier(rid) or not record_shape(record):
            issues.append('record:' + str(rid))
    for actor, ids in snapshot['actor_records'].items():
        if not identifier(actor) or not id_list(ids):
            issues.append('index:' + str(actor))
    return tuple(sorted(issues))

KINDS = ('actor', 'counter', 'provenance', 'correction', 'equivalence')

def edges(s):
    e={k:set() for k in KINDS}; r=s['records']
    for ids in s['actor_records'].values(): e['actor'].update(zip(ids,ids[1:]))
    for kind in ('observation','report'):
        ids=sorted((i for i,v in r.items() if v['kind']==kind),key=lambda i:int(i.split('_')[-1])); e['counter'].update(zip(ids,ids[1:]))
    for i,v in r.items():
        for k,refs in [('provenance',[v['source_record']]),('equivalence',[v['equivalent_to']]),('correction',v['supersedes']+list(v['supersedes_fields']))]:
            e[k].update((j,i) for j in refs if j is not None)
    return e

def feasible(nodes,e):
    g=TopologicalSorter(); [g.add(n) for n in nodes]
    for a,b in sorted(e):
        if a not in nodes or b not in nodes: return False
        g.add(b,a)
    try: tuple(g.static_order()); return True
    except CycleError: return False

def payload_key(value):
    """Hashable typed equality key for validated built-in JSON values."""
    t = type(value)
    if value is None:
        return ('null',)
    if t is bool:
        return ('bool', value)
    if t is int or t is float:
        return ('number', value)
    if t is str:
        return ('string', value)
    if t is list:
        return ('array', tuple(payload_key(x) for x in value))
    return ('object', tuple(sorted((k, payload_key(v)) for k, v in value.items())))


def require_unique_ordinary_deliveries(snapshot, error):
    seen = set()
    for row in snapshot['records'].values():
        if row['kind'] != 'report' or row['equivalent_to'] is not None:
            continue
        key = (row['actor'], row['source_record'], payload_key(row['details']),
               tuple(row['supersedes']),
               tuple(sorted((target, tuple(fields)) for target, fields in row['supersedes_fields'].items())))
        if key in seen:
            raise error('duplicate ordinary delivery class')
        seen.add(key)


def canonical_record_number(record_id, kind):
    prefix = 'obs_' if kind == 'observation' else 'rep_'
    match = re.fullmatch(prefix + r'([0-9]{6,})', record_id)
    if match is None:
        raise KnowledgeError('record id does not match record kind')
    digits = match.group(1)
    if len(digits) > 6 and digits[0] == '0':
        raise KnowledgeError('record id is not canonical')
    try:
        number = int(digits)
    except ValueError as exc:
        raise KnowledgeError('record id is not canonical') from exc
    if number == 0:
        raise KnowledgeError('record id must be positive')
    return number


def require_equivalent_witness(snapshot, error):
    """Only after shape, relational and graph validation have all passed.

    Those stages establish same actor/fact, existing earlier target, matching
    payload and no equivalence chain. The remaining necessary condition is
    that this is a redundant field correction, not an ordinary delivery or a
    new correction itself. No reconstruction of the original request.
    """
    records = snapshot['records']
    seen = set()
    for record in records.values():
        target_id = record['equivalent_to']
        if target_id is None:
            continue
        if record['supersedes'] or record['supersedes_fields']:
            raise error('equivalent delivery cannot introduce correction edges')
        target = records[target_id]
        pairs = [(old, field) for old, fields in target['supersedes_fields'].items() for field in fields]
        if not any(field in record['details'] for _, field in pairs):
            raise error('equivalent delivery has no field correction witness')
        # With exactly one corrected pair, no whole edges, and the same
        # source, the only possible redundant request is the exact retry.
        # Restrict-first uniqueness ensures other records cannot own this pair.
        if (target['source_record'] == record['source_record']
                and not target['supersedes'] and len(pairs) == 1):
            raise error('equivalent delivery is an exact ordinary retry')
        key = (record['actor'], record['source_record'], target_id)
        if key in seen:
            raise error('duplicate equivalent delivery class')
        seen.add(key)

def normalized_state(w):
    """Read-only references to the newly constructed, not-yet-exposed world."""
    return dict(snapshot_version=w.SNAPSHOT_VERSION, facts=w._facts, records=w._records,
                actor_records=w._actor_records, obs_counter=w._obs_counter, report_counter=w._report_counter)

def validate_normalized(w, original_version, error):
    s = normalized_state(w)
    if type(original_version) is not int:
        raise error('unsupported snapshot version representation')
    issues = shape_issues(s, w.SNAPSHOT_VERSION)
    if issues:
        raise error('normalized structural validation: ' + ','.join(issues))
    if not feasible(s['records'], set().union(*edges(s).values())):
        raise error('infeasible chronological dependencies')
    require_equivalent_witness(s, error)
    require_unique_ordinary_deliveries(s, error)


class KnowledgeError(ValueError):
    """Raised when a knowledge operation violates the public contract."""



def _require_json_value(value: Any, field: str) -> None:
    """Reject values that cannot survive a strict JSON save/load unchanged."""
    t = type(value)
    if value is None or t in (str, bool, int):
        return
    if t is float:
        if not math.isfinite(value):
            raise KnowledgeError(f"{field} contains non-finite float")
        return
    if t is list:
        for item in value:
            _require_json_value(item, field)
        return
    if t is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise KnowledgeError(f"{field} contains non-string mapping key")
            _require_json_value(item, field)
        return
    raise KnowledgeError(f"{field} contains non-JSON-safe value")

def _copy_map(value: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise KnowledgeError("details must be a mapping")
    if type(value) is dict and all(type(k) is str and type(v) is str for k,v in value.items()):
        return value.copy()
    copied = deepcopy(dict(value))
    _require_json_value(copied, "details")
    return copied


def _is_subset(candidate: Mapping[str, Any], source: Mapping[str, Any]) -> bool:
    """True when candidate recursively contains no information absent from source."""
    for key, value in candidate.items():
        if key not in source:
            return False
        source_value = source[key]
        if isinstance(value, Mapping):
            if not isinstance(source_value, Mapping) or not _is_subset(value, source_value):
                return False
        elif not value_equal(value, source_value):
            return False
    return True


@dataclass(frozen=True)
class ActorView:
    actor: str
    items: tuple[dict[str, Any], ...]

    def as_dict(self) -> dict[str, Any]:
        return {"actor": self.actor, "items": deepcopy(list(self.items))}

    def has(self, key: str, value: Any = None) -> bool:
        """Convenience query over visible item details only."""
        for item in self.items:
            details = item.get("details", {})
            if key in details and (value is None or value_equal(details[key], value)):
                return True
        return False


class KnowledgeWorld:
    """
    Tiny deterministic per-actor knowledge layer.

    Public contract:
      fact()      -> register authoritative host truth (leaks to no actor)
      observe()   -> give one actor a bounded observation of a fact; may explicitly supersede older information
      report()    -> transmit only information the speaker actually has; may explicitly supersede older information
      view()      -> retrieve one actor's visible knowledge, including current/superseded status, not world truth
      snapshot()  -> JSON-safe exact state
      restore()   -> exact state restore
    """

    SNAPSHOT_VERSION = 5

    def __init__(self) -> None:
        self._facts: dict[str, dict[str, Any]] = {}
        self._records: dict[str, dict[str, Any]] = {}
        self._actor_records: dict[str, list[str]] = {}
        self._obs_counter = 0
        self._report_counter = 0

    def fact(
        self,
        fact_id: str,
        *,
        subject: str,
        predicate: str,
        value: Any,
        metadata: Optional[Mapping[str, Any]] = None,
    ) -> str:
        self._require_id(fact_id, "fact_id")
        self._require_id(subject, "subject")
        self._require_id(predicate, "predicate")
        if fact_id in self._facts:
            raise KnowledgeError(f"fact already exists: {fact_id}")
        _require_json_value(value, "fact value")
        self._facts[fact_id] = {
            "subject": subject,
            "predicate": predicate,
            "value": deepcopy(value),
            "metadata": _copy_map(metadata),
        }
        return fact_id

    def observe(
        self,
        actor: str,
        fact_id: str,
        *,
        details: Mapping[str, Any],
        supersedes: Optional[list[str]] = None,
        supersedes_fields: Optional[Mapping[str, list[str]]] = None,
    ) -> str:
        self._require_id(actor, "actor")
        self._require_id(fact_id, "fact_id")
        if fact_id not in self._facts:
            raise KnowledgeError(f"unknown fact: {fact_id}")
        payload = _copy_map(details)
        if not payload:
            raise KnowledgeError("observation details cannot be empty")
        supersedes_ids = self._validate_supersedes(actor, fact_id, supersedes)
        field_supersedes = self._validate_field_supersedes(
            actor, fact_id, supersedes_fields, supersedes_ids
        )

        self._obs_counter += 1
        record_id = f"obs_{self._obs_counter:06d}"
        self._records[record_id] = {
            "kind": "observation",
            "actor": actor,
            "details": payload,
            "source_record": None,
            "source_actor": None,
            "fact_ref": fact_id,  # internal only; never emitted by view()
            "supersedes": supersedes_ids,
            "supersedes_fields": field_supersedes,
            "equivalent_to": None,
        }
        self._actor_records.setdefault(actor, []).append(record_id)
        return record_id

    def _provenance_actors(self, record_id: str) -> tuple[str, ...]:
        """Actors already present in a record's immutable provenance chain."""
        actors: list[str] = []
        current_id: Optional[str] = record_id
        seen: set[str] = set()
        while current_id is not None:
            if current_id in seen:
                raise KnowledgeError("cyclic provenance detected")
            seen.add(current_id)
            if current_id not in self._records:
                raise KnowledgeError("provenance references missing ancestor")
            record = self._records[current_id]
            actors.append(record["actor"])
            current_id = record["source_record"]
        return tuple(actors)

    def _find_exact_delivery(
        self,
        listener: str,
        source_id: str,
        payload: Mapping[str, Any],
        supersedes: list[str],
        supersedes_fields: Mapping[str, list[str]],
    ) -> Optional[str]:
        """Return an existing identical delivery so exact retries are idempotent."""
        for record_id in self._actor_records.get(listener, []):
            record = self._records[record_id]
            if (
                record["kind"] == "report"
                and record["source_record"] == source_id
                and value_equal(record["details"], payload)
                and record["equivalent_to"] is None
                and record["supersedes"] == supersedes
                and record.get("supersedes_fields", {}) == supersedes_fields
            ):
                return record_id
        return None

    def _actor_supersession_indexes(
        self, actor: str
    ) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
        # Build fail-closed supersession indexes from one actor's records only.
        superseded_by: dict[str, str] = {}
        field_superseded_by: dict[str, dict[str, str]] = {}
        for replacement_id in self._actor_records.get(actor, []):
            record = self._records[replacement_id]
            for old_id in record.get("supersedes", []):
                if old_id in superseded_by:
                    raise KnowledgeError("record is superseded more than once")
                superseded_by[old_id] = replacement_id
            for old_id, fields in record.get("supersedes_fields", {}).items():
                target = field_superseded_by.setdefault(old_id, {})
                for field in fields:
                    if field in target:
                        raise KnowledgeError("record field is superseded more than once")
                    target[field] = replacement_id
        return superseded_by, field_superseded_by

    def _normalize_field_supersedes(
        self, supersedes_fields: Optional[Mapping[str, list[str]]]
    ) -> dict[str, list[str]]:
        if supersedes_fields is None:
            return {}
        if not isinstance(supersedes_fields, Mapping):
            raise KnowledgeError("supersedes_fields must be a mapping of record ids to field lists")
        result: dict[str, list[str]] = {}
        for record_id, fields in supersedes_fields.items():
            self._require_id(record_id, "supersedes_fields record id")
            if not isinstance(fields, list) or not fields:
                raise KnowledgeError("supersedes_fields values must be non-empty lists")
            clean: list[str] = []
            for field in fields:
                self._require_id(field, "superseded field")
                clean.append(field)
            if len(clean) != len(set(clean)):
                raise KnowledgeError("supersedes_fields contains duplicate field")
            result[record_id] = clean
        return result

    def _validate_field_supersedes(
        self,
        actor: str,
        fact_ref: str,
        supersedes_fields: Optional[Mapping[str, list[str]]],
        whole_supersedes: list[str],
    ) -> dict[str, list[str]]:
        result = self._normalize_field_supersedes(supersedes_fields)
        if set(result).intersection(whole_supersedes):
            raise KnowledgeError("record cannot be both fully and partially superseded")
        if not result:
            return result
        full_index, field_index = self._actor_supersession_indexes(actor)
        for record_id, fields in result.items():
            if record_id not in self._records:
                raise KnowledgeError("supersedes_fields references unknown record")
            if record_id not in self._actor_records.get(actor, []):
                raise KnowledgeError("actor cannot supersede fields they do not possess")
            old = self._records[record_id]
            if old["fact_ref"] != fact_ref:
                raise KnowledgeError("field supersession must stay within one fact lineage")
            if record_id in full_index:
                raise KnowledgeError("cannot partially supersede an already superseded record")
            for field in fields:
                if field not in old["details"]:
                    raise KnowledgeError("superseded field does not exist in target record")
                if field in field_index.get(record_id, {}):
                    raise KnowledgeError("record field is already superseded")
        return result

    def _normalize_supersedes(self, supersedes: Optional[list[str]]) -> list[str]:
        if supersedes is None:
            return []
        if not isinstance(supersedes, list):
            raise KnowledgeError("supersedes must be a list of record ids")
        result: list[str] = []
        for record_id in supersedes:
            self._require_id(record_id, "supersedes record id")
            result.append(record_id)
        if len(result) != len(set(result)):
            raise KnowledgeError("supersedes contains duplicate record id")
        return result

    def _validate_supersedes(
        self,
        actor: str,
        fact_ref: str,
        supersedes: Optional[list[str]],
    ) -> list[str]:
        result = self._normalize_supersedes(supersedes)
        if not result:
            return result
        already_superseded, field_index = self._actor_supersession_indexes(actor)
        for record_id in result:
            if record_id not in self._records:
                raise KnowledgeError("supersedes references unknown record")
            if record_id not in self._actor_records.get(actor, []):
                raise KnowledgeError("actor cannot supersede information they do not possess")
            if self._records[record_id]["fact_ref"] != fact_ref:
                raise KnowledgeError("supersession must stay within one fact lineage")
            if record_id in field_index:
                raise KnowledgeError("cannot wholly supersede a partially superseded record")
            if record_id in already_superseded:
                raise KnowledgeError("record is already superseded")
        return result

    def _find_equivalent_delivery(
        self,
        listener: str,
        source_id: str,
        payload: Mapping[str, Any],
        equivalent_to: str,
    ) -> Optional[str]:
        """Identity: listener, source record, correction target and typed payload.

        Redundant field-request subsets for the same delivery class share an ID.
        Ordinary deliveries are distinct; this is not an exact request audit log.
        """
        for record_id in self._actor_records.get(listener, []):
            record = self._records[record_id]
            if (
                record["kind"] == "report"
                and record["source_record"] == source_id
                and value_equal(record["details"], payload)
                and record.get("equivalent_to") == equivalent_to
            ):
                return record_id
        return None

    def _redundant_field_correction_target(
        self,
        actor: str,
        fact_ref: str,
        payload: Mapping[str, Any],
        supersedes_ids: list[str],
        supersedes_fields: Mapping[str, list[str]],
    ) -> Optional[str]:
        """
        Detect a late delivery of a field correction that already reached this actor
        through another provenance path.

        This is intentionally narrow: it applies only when there is no whole-record
        supersession and every requested field has already been superseded to the
        same existing semantic replacement whose payload matches this delivery.
        """
        if supersedes_ids or not supersedes_fields:
            return None
        _, field_index = self._actor_supersession_indexes(actor)
        targets: set[str] = set()
        for old_id, fields in supersedes_fields.items():
            if old_id not in self._records:
                return None
            old = self._records[old_id]
            if old["fact_ref"] != fact_ref or old_id not in self._actor_records.get(actor, []):
                return None
            for field in fields:
                replacement_id = field_index.get(old_id, {}).get(field)
                if replacement_id is None:
                    return None
                replacement = self._records[replacement_id]
                if field not in payload or not value_equal(replacement["details"].get(field), payload[field]):
                    return None
                targets.add(replacement_id)
        if len(targets) != 1:
            return None
        target_id = next(iter(targets))
        target = self._records[target_id]
        if target["actor"] != actor or target["fact_ref"] != fact_ref:
            return None
        if target.get("equivalent_to") is not None:
            return None
        if not value_equal(target["details"], payload):
            return None
        return target_id

    def report(
        self,
        speaker: str,
        listener: str,
        source_id: str,
        *,
        details: Optional[Mapping[str, Any]] = None,
        supersedes: Optional[list[str]] = None,
        supersedes_fields: Optional[Mapping[str, list[str]]] = None,
    ) -> str:
        self._require_id(speaker, "speaker")
        self._require_id(listener, "listener")
        self._require_id(source_id, "source_id")
        if source_id not in self._records:
            raise KnowledgeError(f"unknown source record: {source_id}")
        if source_id not in self._actor_records.get(speaker, []):
            raise KnowledgeError("speaker cannot report information they do not possess")

        source = self._records[source_id]
        source_details = source["details"]
        payload = (source_details.copy() if all(type(v) is str for v in source_details.values())
                   else deepcopy(source_details)) if details is None else _copy_map(details)
        if not payload:
            raise KnowledgeError("report details cannot be empty")
        if not _is_subset(payload, source_details):
            raise KnowledgeError("report contains information unavailable to speaker")

        if listener in self._provenance_actors(source_id):
            raise KnowledgeError("report would create a provenance cycle")

        supersedes_ids = self._normalize_supersedes(supersedes)
        field_supersedes = self._normalize_field_supersedes(supersedes_fields)
        existing = self._find_exact_delivery(
            listener, source_id, payload, supersedes_ids, field_supersedes
        )
        if existing is not None:
            return existing

        equivalent_to = self._redundant_field_correction_target(
            listener, source["fact_ref"], payload, supersedes_ids, field_supersedes
        )
        if equivalent_to is not None:
            equivalent_delivery = self._find_equivalent_delivery(
                listener, source_id, payload, equivalent_to
            )
            if equivalent_delivery is not None:
                return equivalent_delivery
        if equivalent_to is None:
            supersedes_ids = self._validate_supersedes(listener, source["fact_ref"], supersedes_ids)
            field_supersedes = self._validate_field_supersedes(
                listener, source["fact_ref"], field_supersedes, supersedes_ids
            )
        else:
            # The semantic correction already exists for this listener. Preserve this
            # additional delivery/provenance path without re-superseding knowledge.
            supersedes_ids = []
            field_supersedes = {}

        self._report_counter += 1
        record_id = f"rep_{self._report_counter:06d}"
        self._records[record_id] = {
            "kind": "report",
            "actor": listener,
            "details": payload,
            "source_record": source_id,
            "source_actor": speaker,
            "fact_ref": source["fact_ref"],
            "supersedes": supersedes_ids,
            "supersedes_fields": field_supersedes,
            "equivalent_to": equivalent_to,
        }
        self._actor_records.setdefault(listener, []).append(record_id)
        return record_id

    def view(
        self,
        actor: str,
        *,
        include_provenance: bool = True,
        current_only: bool = False,
        include_status: bool = False,
        fact_id: Optional[str] = None,
    ) -> ActorView:
        self._require_id(actor, "actor")
        if fact_id is not None:
            self._require_id(fact_id, "fact_id")
        superseded_by, field_superseded_by = self._actor_supersession_indexes(actor)
        items: list[dict[str, Any]] = []
        for record_id in self._actor_records.get(actor, []):
            record = self._records[record_id]
            if fact_id is not None and record["fact_ref"] != fact_id:
                continue
            replacement_id = superseded_by.get(record_id)
            field_replacements = field_superseded_by.get(record_id, {})
            equivalent_to = record.get("equivalent_to")
            if current_only and (replacement_id is not None or equivalent_to is not None):
                continue
            current_details = {
                key: value if type(value) is str else deepcopy(value)
                for key, value in record["details"].items()
                if key not in field_replacements
            } if current_only or include_status else {}
            if current_only and not current_details:
                continue
            item: dict[str, Any] = {
                "id": record_id,
                "kind": record["kind"],
                "details": current_details if current_only else (
                    record["details"].copy() if all(type(v) is str for v in record["details"].values())
                    else deepcopy(record["details"])),
            }
            if include_status:
                item["current"] = replacement_id is None and equivalent_to is None and bool(current_details)
                item["superseded_by"] = replacement_id
                item["equivalent_to"] = equivalent_to
                item["superseded_fields"] = deepcopy(field_replacements)
                item["current_details"] = current_details
            if include_provenance:
                item["source_actor"] = record["source_actor"]
                item["source_record"] = record["source_record"]
            items.append(item)
        return ActorView(actor=actor, items=tuple(items))

    def snapshot(self) -> dict[str, Any]:
        """Return an exact JSON-safe snapshot. Caller receives a deep copy."""
        return deepcopy(self._snapshot_data())

    def _snapshot_data(self):
        # Internal borrowed envelope; only synchronous serialization may consume it.
        return {
            "snapshot_version": self.SNAPSHOT_VERSION,
            "facts": self._facts,
            "records": self._records,
            "actor_records": self._actor_records,
            "obs_counter": self._obs_counter,
            "report_counter": self._report_counter,
        }

    @classmethod
    def restore(cls, snapshot: Mapping[str, Any]) -> "KnowledgeWorld":
        """Load validated v1-v5 snapshots; new saves use the v5 contract."""
        try:
            world = cls._restore_native(snapshot)
        except (KeyError, TypeError, AttributeError) as exc:
            expected_version = 4 if isinstance(snapshot, Mapping) and snapshot.get("snapshot_version") == 4 else cls.SNAPSHOT_VERSION
            if shape_issues(snapshot, expected_version):
                raise KnowledgeError("malformed snapshot structure") from exc
            raise
        validate_normalized(world, snapshot["snapshot_version"], KnowledgeError)
        return world

    @classmethod
    def _restore_native(cls, snapshot: Mapping[str, Any]) -> "KnowledgeWorld":
        if not isinstance(snapshot, Mapping):
            raise KnowledgeError("snapshot must be a mapping")
        required = {
            "snapshot_version",
            "facts",
            "records",
            "actor_records",
            "obs_counter",
            "report_counter",
        }
        if set(snapshot.keys()) != required:
            raise KnowledgeError("snapshot keys do not match the v0 contract")
        if snapshot["snapshot_version"] not in {1, 2, 3, 4, cls.SNAPSHOT_VERSION}:
            raise KnowledgeError("unsupported snapshot version")
        if not isinstance(snapshot["facts"], Mapping):
            raise KnowledgeError("snapshot facts must be a mapping")
        if not isinstance(snapshot["records"], Mapping):
            raise KnowledgeError("snapshot records must be a mapping")
        if not isinstance(snapshot["actor_records"], Mapping):
            raise KnowledgeError("snapshot actor_records must be a mapping")
        if not isinstance(snapshot["obs_counter"], int) or snapshot["obs_counter"] < 0:
            raise KnowledgeError("invalid obs_counter")
        if not isinstance(snapshot["report_counter"], int) or snapshot["report_counter"] < 0:
            raise KnowledgeError("invalid report_counter")

        world = cls()
        world._facts = deepcopy(dict(snapshot["facts"]))
        world._records = deepcopy(dict(snapshot["records"]))
        if snapshot["snapshot_version"] in {1, 2, 3}:
            for record in world._records.values():
                if not isinstance(record, Mapping):
                    raise KnowledgeError("snapshot record must be a mapping")
                if snapshot["snapshot_version"] == 1:
                    record["supersedes"] = []
                record["supersedes_fields"] = {}
                record["equivalent_to"] = None
        world._actor_records = deepcopy(dict(snapshot["actor_records"]))
        world._obs_counter = snapshot["obs_counter"]
        world._report_counter = snapshot["report_counter"]
        world._validate_restored_state()
        return world

    def truth(self, fact_id: str) -> dict[str, Any]:
        """Host-only truth query. Never pass this object to an NPC as its view."""
        self._require_id(fact_id, "fact_id")
        if fact_id not in self._facts:
            raise KnowledgeError(f"unknown fact: {fact_id}")
        return deepcopy(self._facts[fact_id])

    def _validate_restored_state(self) -> None:
        record_owners: dict[str, int] = {}
        for actor, record_ids in self._actor_records.items():
            self._require_id(actor, "snapshot actor")
            if not isinstance(record_ids, list):
                raise KnowledgeError("actor record list must be a list")
            if len(record_ids) != len(set(record_ids)):
                raise KnowledgeError("actor record list contains duplicate record")
            for record_id in record_ids:
                if record_id not in self._records:
                    raise KnowledgeError("actor references missing record")
                record = self._records[record_id]
                if not isinstance(record, Mapping):
                    raise KnowledgeError("snapshot record must be a mapping")
                if record.get("actor") != actor:
                    raise KnowledgeError("record actor mismatch")
                record_owners[record_id] = record_owners.get(record_id, 0) + 1

        for fact_id, fact in self._facts.items():
            self._require_id(fact_id, "snapshot fact_id")
            if not isinstance(fact, Mapping):
                raise KnowledgeError("snapshot fact must be a mapping")
            if set(fact.keys()) != {"subject", "predicate", "value", "metadata"}:
                raise KnowledgeError("invalid restored fact shape")
            self._require_id(fact["subject"], "snapshot fact subject")
            self._require_id(fact["predicate"], "snapshot fact predicate")
            if not isinstance(fact["metadata"], Mapping):
                raise KnowledgeError("snapshot fact metadata must be a mapping")
            _require_json_value(fact["value"], "snapshot fact value")
            _require_json_value(fact["metadata"], "snapshot fact metadata")

        max_obs = 0
        max_report = 0
        obs_count = report_count = 0
        for record_id, record in self._records.items():
            if record_owners.get(record_id, 0) != 1:
                raise KnowledgeError("record must appear exactly once in actor index")
            required = {"kind", "actor", "details", "source_record", "source_actor", "fact_ref", "supersedes", "supersedes_fields", "equivalent_to"}
            if set(record.keys()) != required:
                raise KnowledgeError(f"invalid restored record shape: {record_id}")
            if record["kind"] not in {"observation", "report"}:
                raise KnowledgeError("invalid record kind")
            number = canonical_record_number(record_id, record["kind"])
            if record["kind"] == "observation":
                max_obs = max(max_obs, number)
                obs_count += 1
            else:
                max_report = max(max_report, number)
                report_count += 1
            if record["fact_ref"] not in self._facts:
                raise KnowledgeError("record references missing fact")
            if not isinstance(record["supersedes"], list):
                raise KnowledgeError("record supersedes must be a list")
            if len(record["supersedes"]) != len(set(record["supersedes"])):
                raise KnowledgeError("record supersedes contains duplicates")
            if not isinstance(record["supersedes_fields"], Mapping):
                raise KnowledgeError("record supersedes_fields must be a mapping")
            for target_id, fields in record["supersedes_fields"].items():
                self._require_id(target_id, "snapshot supersedes_fields record id")
                if not isinstance(fields, list) or not fields:
                    raise KnowledgeError("record supersedes_fields values must be non-empty lists")
                if len(fields) != len(set(fields)):
                    raise KnowledgeError("record supersedes_fields contains duplicate field")
                for field in fields:
                    self._require_id(field, "snapshot superseded field")
            if not isinstance(record["details"], Mapping) or not record["details"]:
                raise KnowledgeError("record details must be non-empty mapping")
            _require_json_value(record["details"], "snapshot record details")
            equivalent_to = record["equivalent_to"]
            if equivalent_to is not None:
                self._require_id(equivalent_to, "snapshot equivalent_to")
                if record["kind"] != "report":
                    raise KnowledgeError("only reports may be semantic-equivalent deliveries")
                if equivalent_to == record_id or equivalent_to not in self._records:
                    raise KnowledgeError("equivalent_to references invalid record")
                target = self._records[equivalent_to]
                if target.get("actor") != record["actor"] or target.get("fact_ref") != record["fact_ref"]:
                    raise KnowledgeError("equivalent_to must stay within actor and fact lineage")
                if target.get("equivalent_to") is not None:
                    raise KnowledgeError("equivalent_to cannot chain through another equivalent delivery")
                if not value_equal(target.get("details", {}), record["details"]):
                    raise KnowledgeError("equivalent delivery payload must match target")
            if record["kind"] == "observation":
                if record["source_record"] is not None or record["source_actor"] is not None:
                    raise KnowledgeError("observation cannot have report provenance")
            else:
                source_id = record["source_record"]
                if source_id not in self._records:
                    raise KnowledgeError("report references missing source")
                source = self._records[source_id]
                if source["actor"] != record["source_actor"]:
                    raise KnowledgeError("report source actor mismatch")
                if source["fact_ref"] != record["fact_ref"]:
                    raise KnowledgeError("report fact lineage mismatch")
                if not _is_subset(record["details"], source["details"]):
                    raise KnowledgeError("restored report contains unavailable information")
                if record["actor"] in self._provenance_actors(source_id):
                    raise KnowledgeError("restored report contains provenance cycle")

        superseded_by: dict[str, str] = {}
        for replacement_id, record in self._records.items():
            for old_id in record["supersedes"]:
                if old_id not in self._records:
                    raise KnowledgeError("supersedes references missing record")
                old = self._records[old_id]
                if old["actor"] != record["actor"]:
                    raise KnowledgeError("supersession actor mismatch")
                if old["fact_ref"] != record["fact_ref"]:
                    raise KnowledgeError("supersession fact lineage mismatch")
                if old_id == replacement_id:
                    raise KnowledgeError("record cannot supersede itself")
                if old_id in superseded_by:
                    raise KnowledgeError("record is superseded more than once")
                superseded_by[old_id] = replacement_id

        field_superseded_by: dict[str, dict[str, str]] = {}
        for replacement_id, record in self._records.items():
            for old_id, fields in record["supersedes_fields"].items():
                if old_id not in self._records:
                    raise KnowledgeError("supersedes_fields references missing record")
                old = self._records[old_id]
                if old["actor"] != record["actor"]:
                    raise KnowledgeError("field supersession actor mismatch")
                if old["fact_ref"] != record["fact_ref"]:
                    raise KnowledgeError("field supersession fact lineage mismatch")
                if old_id == replacement_id:
                    raise KnowledgeError("record cannot partially supersede itself")
                if old_id in record["supersedes"]:
                    raise KnowledgeError("record cannot be both fully and partially superseded")
                if old_id in superseded_by:
                    raise KnowledgeError("cannot partially supersede fully superseded record")
                target = field_superseded_by.setdefault(old_id, {})
                for field in fields:
                    if field not in old["details"]:
                        raise KnowledgeError("superseded field missing from target record")
                    if field in target:
                        raise KnowledgeError("record field is superseded more than once")
                    target[field] = replacement_id

        for start_id in self._records:
            seen: set[str] = set()
            current_id: Optional[str] = start_id
            while current_id in superseded_by:
                if current_id in seen:
                    raise KnowledgeError("cyclic supersession detected")
                seen.add(current_id)
                current_id = superseded_by[current_id]

        if self._obs_counter != max_obs:
            raise KnowledgeError("obs_counter does not match restored records")
        if self._report_counter != max_report:
            raise KnowledgeError("report_counter does not match restored records")
        if max_obs != obs_count or max_report != report_count:
            raise KnowledgeError("record id sequence contains gaps")

    @staticmethod
    def _require_id(value: str, field: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise KnowledgeError(f"{field} must be a non-empty string")
