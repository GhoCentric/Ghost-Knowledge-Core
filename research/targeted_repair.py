"""Research-only exact source composition; no edits to the shipped implementation."""
from collections.abc import Mapping
import sys
import types
from research.hardening_adjudication import replace_once
from research.hardening_forensics import source_for
from research.runtime_boundary_experiment import type_first
from research.structural_integrity_experiment import digest
from research.integrated_qualification import guarded_world

BASE_SHA = '66b3587ed9f4b09ed10897ba66b95b662f84119286e1f6c2faefc34a044c11ae'
RESTRICT_SHA = 'a278ab9b98a8ef1b9f88487019982516e9f413a48aadab442c7a4c270dfa70c5'


def value_equal(a, b):
    """Compare JSON values without treating booleans as numbers.

    Unlike the finite decoded-JSON oracle, honor the existing Mapping runtime
    interface. No lexical normalization or coercion of integer to float.
    """
    if isinstance(a, Mapping):
        return isinstance(b, Mapping) and a.keys() == b.keys() and all(value_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(value_equal(x, y) for x, y in zip(a, b))
    if type(a) is bool:
        return a is b
    if type(a) in (int, float):
        return type(b) in (int, float) and a == b
    if a is None:
        return b is None
    return isinstance(a, str) and isinstance(b, str) and a == b


def require_equivalent_witness(snapshot, error):
    """Only after shape, relational and graph validation have all passed.

    Those stages establish same actor/fact, existing earlier target, matching
    payload and no equivalence chain. The remaining necessary condition is
    that this is a redundant field correction, not an ordinary delivery or a
    new correction itself. No reconstruction of the original request.
    """
    records = snapshot['records']
    for record in records.values():
        target_id = record['equivalent_to']
        if target_id is None:
            continue
        if record['supersedes'] or record['supersedes_fields']:
            raise error('equivalent delivery cannot introduce correction edges')
        target = records[target_id]
        if not any(field in record['details'] for fields in target['supersedes_fields'].values() for field in fields):
            raise error('equivalent delivery has no field correction witness')


def candidate_source(base):
    if digest(base.encode()) != BASE_SHA:
        raise ValueError('unexpected production source hash')
    s = type_first(source_for(base, 'restrict'))
    if digest(s.encode()) != RESTRICT_SHA:
        raise ValueError('unexpected restrict/type-first source hash')
    s = replace_once(s, 'from typing import Any, Dict, Mapping, Optional',
                     'from typing import Any, Dict, Mapping, Optional\nfrom research.targeted_repair import value_equal')
    s = replace_once(s, 'elif value != source_value:', 'elif not value_equal(value, source_value):')
    s = replace_once(s, 'value is None or details[key] == value', 'value is None or value_equal(details[key], value)')
    s = replace_once(s, 'and record["details"] == payload\n                and record["supersedes"] == supersedes',
                     'and value_equal(record["details"], payload)\n                and record["equivalent_to"] is None\n                and record["supersedes"] == supersedes')
    s = replace_once(s, 'and record["details"] == payload\n                and record.get("equivalent_to") == equivalent_to',
                     'and value_equal(record["details"], payload)\n                and record.get("equivalent_to") == equivalent_to')
    s = replace_once(s, 'replacement["details"].get(field) != payload[field]',
                     'not value_equal(replacement["details"].get(field), payload[field])')
    s = replace_once(s, 'if dict(target["details"]) != dict(payload):',
                     'if not value_equal(target["details"], payload):')
    return replace_once(s, 'if dict(target.get("details", {})) != dict(record["details"]):',
                        'if not value_equal(target.get("details", {}), record["details"]):')


def candidate_module(base, source_path):
    s = candidate_source(base)
    source_path.write_text(s)
    m = types.ModuleType('targeted_repair_candidate')
    m.__file__ = str(source_path.resolve())
    sys.modules[m.__name__] = m
    exec(compile(s, m.__file__, 'exec'), m.__dict__)
    guard = guarded_world(m, chronology=True)

    class RepairedWorld(guard):
        @classmethod
        def restore(cls, snapshot):
            world = super().restore(snapshot)
            require_equivalent_witness(snapshot, m.KnowledgeError)
            return world

    m.KnowledgeWorld = RepairedWorld
    return m
