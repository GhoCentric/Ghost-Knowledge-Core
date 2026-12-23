"""Only exact boundary fast paths and immutable-string copying in private native candidates."""
from pathlib import Path
import hashlib
import difflib
import shutil
import sys

API='7df512ce9ce555ff5eda9ce5928b625bfee1e865f0e1d14625e3293f43c7c541'
CORE='88029c9d1cbabc9bd31c1428f06902a28d1d0612a2fbade3ddb3172a91096d50'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def exact(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b,1)

def boundary(s):
    s=exact(s,'chr(34) not in value and chr(92) not in value','\'"\' not in value and "\\\\" not in value')
    s=exact(s,'''def _bounded(value, limit):
    _check(value, MAX_DEPTH, [0], 512, limit)
    if type(value) is not str and len(_encode(value)) > limit:
        raise KnowledgeError('JSON byte budget exceeded')''','''def _bounded(value, limit):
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
        raise KnowledgeError('JSON byte budget exceeded')''')
    s=exact(s,'''    _bounded(value, MAX_ID_BYTES)

def _corrections(whole, fields):
    _bounded([whole, fields], MAX_CORRECTION_BYTES)''','''    if len(value) > MAX_ID_BYTES or _string_bytes(value) > MAX_ID_BYTES:
        raise KnowledgeError('JSON string budget exceeded')

def _corrections(whole, fields):
    if whole is None and (fields is None or (type(fields) is dict and not fields)):
        return
    _bounded([whole, fields], MAX_CORRECTION_BYTES)''')
    return s

def copying(s):
    s=exact(s,'''    copied = deepcopy(dict(value))
    _require_json_value(copied, "details")''','''    if type(value) is dict and all(type(k) is str and type(v) is str for k,v in value.items()):
        return value.copy()
    copied = deepcopy(dict(value))
    _require_json_value(copied, "details")''')
    s=exact(s,'''        payload = deepcopy(source_details) if details is None else _copy_map(details)''','''        payload = _copy_map(source_details) if details is None else _copy_map(details)''')
    # _copy_map on previously validated source details adds validation for nested values;
    # retain original nested deepcopy instead, so no new requirement or extra traversal.
    s=exact(s,'''        payload = _copy_map(source_details) if details is None else _copy_map(details)''','''        payload = (source_details.copy() if all(type(v) is str for v in source_details.values())
                   else deepcopy(source_details)) if details is None else _copy_map(details)''')
    s=exact(s,'''                key: deepcopy(value)
                for key, value in record["details"].items()''','''                key: value if type(value) is str else deepcopy(value)
                for key, value in record["details"].items()''')
    s=exact(s,'''                "details": current_details if current_only else deepcopy(record["details"]),''','''                "details": current_details if current_only else (
                    record["details"].copy() if all(type(v) is str for v in record["details"].values())
                    else deepcopy(record["details"])),''')
    return s

def main(work,e):
    src=work/'ghost_knowledge_native'
    assert sha(src/'api.py')==API and sha(src/'_core.py')==CORE
    api=(src/'api.py').read_text(); core=(src/'_core.py').read_text()
    for label,a,b in [('boundary',boundary(api),core),('copy',api,copying(core)),('combined',boundary(api),copying(core))]:
        folder=work/('ghost_knowledge_'+label)
        folder.mkdir()
        shutil.copyfile(src/'__init__.py',folder/'__init__.py')
        for n,old,new in [('api.py',api,a),('_core.py',core,b)]:
            compile(new,n,'exec')
            (folder/n).write_text(new)
            (e/(label+'_'+n+'.diff')).write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='native/'+n,tofile=label+'/'+n)))
            print(label,n,sha(folder/n))
    assert sha(src/'api.py')==API and sha(src/'_core.py')==CORE

if __name__=='__main__': main(Path(sys.argv[1]),Path(sys.argv[2]))
