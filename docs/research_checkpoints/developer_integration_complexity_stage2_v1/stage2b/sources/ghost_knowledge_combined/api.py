"""Bounded, single-owner direct Python preview; reviewed core stays private."""
import json
import math
import hashlib
from pathlib import Path
import stat
from ._core import KnowledgeWorld as _World, KnowledgeError, ActorView

MAX_ACTORS = 1000
MAX_RECORDS = 2000
MAX_FACTS = 256
MAX_BYTES = 8 * 1024 * 1024
MAX_DEPTH = 24
MAX_INTEGER = 10**128 - 1
MAX_PAYLOAD_BYTES = 1024
MAX_CORRECTION_BYTES = 1024
MAX_ID_BYTES = 128

def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')

def _string_bytes(value):
    # ASCII printable except JSON escape characters has exactly two quote bytes.
    if value.isascii() and value.isprintable() and '"' not in value and "\\" not in value:
        return len(value)+2
    return len(_encode(value))

def _check(value, depth, nodes, max_nodes, max_text):
    nodes[0] += 1
    if depth < 0 or nodes[0] > max_nodes:
        raise KnowledgeError('JSON depth or node budget exceeded')
    t = type(value)
    if t is int:
        if abs(value) > MAX_INTEGER:
            raise KnowledgeError('integer exceeds 128 decimal digits')
    elif t is float:
        if not math.isfinite(value):
            raise KnowledgeError('nonfinite number')
    elif t is str:
        if len(value) > max_text or _string_bytes(value) > max_text:
            raise KnowledgeError('JSON string budget exceeded')
    elif t is list:
        for item in value:
            _check(item, depth-1, nodes, max_nodes, max_text)
    elif t is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise KnowledgeError('JSON object keys must be plain strings')
            _check(key, depth-1, nodes, max_nodes, max_text)
            _check(item, depth-1, nodes, max_nodes, max_text)
    elif value is not None and t is not bool:
        raise KnowledgeError('only plain JSON values are supported')

def _bounded(value, limit):
    # Exact compact JSON bytes for flat plain string maps. All other shapes
    # retain the original depth, node, type and encoder checks.
    if type(value) is dict and len(value) <= 255 and all(type(k) is str and type(v) is str for k,v in value.items()):
        size = 2
        for k,v in value.items():
            if len(k) > limit or len(v) > limit:
                raise KnowledgeError('JSON string budget exceeded')
            kb, vb = _string_bytes(k), _string_bytes(v)
            if kb > limit or vb > limit:
                raise KnowledgeError('JSON string budget exceeded')
            size += kb + vb + 2
        if value:
            size -= 1
        if size > limit:
            raise KnowledgeError('JSON byte budget exceeded')
        return
    _check(value, MAX_DEPTH, [0], 512, limit)
    if type(value) is not str and len(_encode(value)) > limit:
        raise KnowledgeError('JSON byte budget exceeded')

def _identifier(value):
    if type(value) is not str or not value.strip():
        raise KnowledgeError('identifier must be a nonempty plain string')
    if len(value) > MAX_ID_BYTES or _string_bytes(value) > MAX_ID_BYTES:
        raise KnowledgeError('JSON string budget exceeded')

def _corrections(whole, fields):
    if whole is None and (fields is None or (type(fields) is dict and not fields)):
        return
    _bounded([whole, fields], MAX_CORRECTION_BYTES)

def _unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise KnowledgeError('duplicate JSON object key')
        result[k] = v
    return result

def _bad_constant(token):
    raise KnowledgeError('nonfinite JSON token: '+token)

def _parse_int(token):
    if len(token.lstrip('-')) > 128:
        raise KnowledgeError('integer exceeds 128 decimal digits')
    return int(token)

def _decode(raw):
    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        raise KnowledgeError('expected bytes within 8 MiB save budget')
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=_unique,
                          parse_constant=_bad_constant, parse_int=_parse_int)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise KnowledgeError('invalid or out-of-budget JSON') from exc

def _state_bounds(state, version):
    if type(state) is not dict or type(state.get('snapshot_version')) is not int or state['snapshot_version'] != version:
        raise KnowledgeError('unsupported preview snapshot version')
    _check(state, MAX_DEPTH+8, [0], 2_000_000, MAX_PAYLOAD_BYTES)
    for name, limit in [('facts', MAX_FACTS), ('records', MAX_RECORDS), ('actor_records', MAX_ACTORS)]:
        if type(state.get(name)) is not dict or len(state[name]) > limit:
            raise KnowledgeError('invalid or over-budget '+name)
    if len(_encode(state)) > MAX_BYTES:
        raise KnowledgeError('save byte budget exceeded')
    for k, fact in state['facts'].items():
        _identifier(k)
        if type(fact) is not dict:
            raise KnowledgeError('invalid fact')
        _identifier(fact.get('subject'))
        _identifier(fact.get('predicate'))
        _bounded([fact.get('value'), fact.get('metadata')], MAX_PAYLOAD_BYTES)
    for k, row in state['records'].items():
        _identifier(k)
        if type(row) is not dict:
            raise KnowledgeError('invalid record')
        for name in ('actor', 'fact_ref'):
            _identifier(row.get(name))
        for name in ('source_record', 'source_actor', 'equivalent_to'):
            if row.get(name) is not None:
                _identifier(row[name])
        _bounded(row.get('details'), MAX_PAYLOAD_BYTES)
        _corrections(row.get('supersedes'), row.get('supersedes_fields'))
    for actor in state['actor_records']:
        _identifier(actor)

class KnowledgeWorld:
    """Public preview adapter. Host owns all behavior, files and scheduling."""
    SNAPSHOT_VERSION = 5

    def __init__(self):
        self._world = _World()

    def fact(self, fact_id, *, subject, predicate, value, metadata=None):
        for v in (fact_id, subject, predicate):
            _identifier(v)
        _bounded([value, metadata], MAX_PAYLOAD_BYTES)
        if len(self._world._facts) >= MAX_FACTS:
            raise KnowledgeError('fact capacity reached')
        return self._world.fact(fact_id, subject=subject, predicate=predicate, value=value, metadata=metadata)

    def _actor(self, actor):
        _identifier(actor)
        if actor not in self._world._actor_records and len(self._world._actor_records) >= MAX_ACTORS:
            raise KnowledgeError('actor capacity reached')

    def observe(self, actor, fact_id, *, details, supersedes=None, supersedes_fields=None):
        self._actor(actor)
        _identifier(fact_id)
        _bounded(details, MAX_PAYLOAD_BYTES)
        _corrections(supersedes, supersedes_fields)
        if len(self._world._records) >= MAX_RECORDS:
            raise KnowledgeError('record capacity reached')
        return self._world.observe(actor, fact_id, details=details, supersedes=supersedes, supersedes_fields=supersedes_fields)

    def report(self, speaker, listener, source_id, *, details=None, supersedes=None, supersedes_fields=None):
        _identifier(speaker)
        self._actor(listener)
        _identifier(source_id)
        _bounded(details, MAX_PAYLOAD_BYTES)
        _corrections(supersedes, supersedes_fields)
        args = dict(details=details, supersedes=supersedes, supersedes_fields=supersedes_fields)
        if len(self._world._records) >= MAX_RECORDS:
            # Preserve idempotent retries even when new delivery is forbidden.
            trial = _World.restore(self._world.snapshot())
            result = trial.report(speaker, listener, source_id, **args)
            if len(trial._records) > MAX_RECORDS:
                raise KnowledgeError('record capacity reached')
            return result
        return self._world.report(speaker, listener, source_id, **args)

    def view(self, actor, *, include_provenance=True, current_only=False, include_status=False, fact_id=None):
        _identifier(actor)
        if fact_id is not None:
            _identifier(fact_id)
        return self._world.view(actor, include_provenance=include_provenance,
                                current_only=current_only, include_status=include_status, fact_id=fact_id)

    def truth(self, fact_id):
        _identifier(fact_id)
        return self._world.truth(fact_id)

    def snapshot(self):
        return self._world.snapshot()

    @classmethod
    def restore(cls, state):
        _state_bounds(state, 5)
        result = cls()
        try:
            result._world = _World.restore(state)
        except (RecursionError, OverflowError) as exc:
            raise KnowledgeError('restore resource boundary') from exc
        return result

    def to_bytes(self):
        # Public snapshot remains detached; honor subclass snapshot overrides.
        state = self._world._snapshot_data() if type(self) is KnowledgeWorld and type(self._world) is _World else self.snapshot()
        raw = _encode(state)
        if len(raw) > MAX_BYTES:
            raise KnowledgeError('save byte budget exceeded')
        return raw

    @classmethod
    def from_bytes(cls, raw):
        return cls.restore(_decode(raw))

def _read_regular(path):
    path = Path(path)
    if not stat.S_ISREG(path.stat().st_mode):
        raise KnowledgeError('expected regular file')
    with path.open('rb') as f:
        raw = f.read(MAX_BYTES+1)
    return raw

def save_new(world, destination):
    raw = world.to_bytes()
    with Path(destination).open('xb') as f:
        f.write(raw)
    return hashlib.sha256(raw).hexdigest()

def load(path):
    return KnowledgeWorld.from_bytes(_read_regular(path))

def copy_v4(source, destination):
    raw = _read_regular(source)
    state = _decode(raw)
    _state_bounds(state, 4)
    decoded = _World.restore(state).snapshot()
    if _encode(decoded) != _encode(dict(state, snapshot_version=5)):
        raise KnowledgeError('migration changes more than version')
    world = KnowledgeWorld.restore(decoded)
    output = world.to_bytes()
    with Path(destination).open('xb') as f:
        f.write(output)
    if _read_regular(destination) != output:
        raise KnowledgeError('migration output verification failed')
    return dict(input_sha256=hashlib.sha256(raw).hexdigest(),
                output_sha256=hashlib.sha256(output).hexdigest())
