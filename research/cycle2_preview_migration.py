"""Research-only, copy-only V4 screening; no reverse conversion."""
import hashlib
import json
from pathlib import Path
from research.cycle2_closure_candidate import KnowledgeWorld, KnowledgeError

MAX_INPUT_BYTES = 8 * 1024 * 1024  # proposed screening-tool limit, not engine limit

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise KnowledgeError('duplicate JSON object key')
        result[key] = value
    return result

def nonfinite(token):
    raise KnowledgeError('nonfinite JSON token: '+token)

def encode(snapshot):
    return json.dumps(snapshot,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')

def screen_v4_bytes(raw):
    if len(raw) > MAX_INPUT_BYTES:
        raise KnowledgeError('migration input exceeds screening byte limit')
    try:
        state = json.loads(raw.decode('utf-8'),object_pairs_hook=unique_object,parse_constant=nonfinite)
    except (ValueError,UnicodeError,RecursionError) as exc:
        raise KnowledgeError('invalid migration JSON: '+str(exc)) from exc
    if type(state) is not dict or type(state.get('snapshot_version')) is not int or state['snapshot_version'] != 4:
        raise KnowledgeError('only explicit V4 saves are supported for copy-only screening')
    world = KnowledgeWorld.restore(state)
    output = encode(world.snapshot())
    expected = encode(dict(state,snapshot_version=5))
    if output != expected:
        raise KnowledgeError('screened save changed beyond version boundary')
    return output

def copy_v4(source, destination):
    """Never rewrite source or an existing destination; caller owns files exclusively."""
    with Path(source).open('rb') as f:
        raw=f.read(MAX_INPUT_BYTES+1)
    output=screen_v4_bytes(raw)
    with Path(destination).open('xb') as f:
        f.write(output)
    return dict(input_sha256=hashlib.sha256(raw).hexdigest(),
                output_sha256=hashlib.sha256(output).hexdigest(),
                input_bytes=len(raw),output_bytes=len(output))
