"""Create a private, hash-bound two-file candidate; original package untouched."""
from pathlib import Path
import hashlib
import shutil
import difflib
import sys

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def patch(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new,1)

def main(work,e):
    src=work/'ghost_knowledge_preview'
    dest=work/'ghost_knowledge_native'
    assert sha(src/'_core.py')=='5ce2ab85dcc74f7eff58cd08cca9eb38b056e5966a9c5c9be93b560c15793ce0'
    assert sha(src/'api.py')=='e8da28bafb6e028f4a000ce0817895fdc6585b817a4ffa671ba7427c62d7e4fe'
    dest.mkdir()
    shutil.copyfile(src/'__init__.py',dest/'__init__.py')
    a=(src/'_core.py').read_text()
    b=patch(a,'        include_status: bool = False,\n    ) -> ActorView:\n        self._require_id(actor, "actor")',
              '        include_status: bool = False,\n        fact_id: Optional[str] = None,\n    ) -> ActorView:\n        self._require_id(actor, "actor")\n        if fact_id is not None:\n            self._require_id(fact_id, "fact_id")')
    b=patch(b,'            record = self._records[record_id]\n            replacement_id = superseded_by.get(record_id)',
              '            record = self._records[record_id]\n            if fact_id is not None and record["fact_ref"] != fact_id:\n                continue\n            replacement_id = superseded_by.get(record_id)')
    (dest/'_core.py').write_text(b)
    aa=(src/'api.py').read_text()
    bb=patch(aa,'    def view(self, actor, *, include_provenance=True, current_only=False, include_status=False):\n        _identifier(actor)\n        return self._world.view(actor, include_provenance=include_provenance,\n                                current_only=current_only, include_status=include_status)',
               '    def view(self, actor, *, include_provenance=True, current_only=False, include_status=False, fact_id=None):\n        _identifier(actor)\n        if fact_id is not None:\n            _identifier(fact_id)\n        return self._world.view(actor, include_provenance=include_provenance,\n                                current_only=current_only, include_status=include_status, fact_id=fact_id)')
    (dest/'api.py').write_text(bb)
    for n,old,new in (('_core.py',a,b),('api.py',aa,bb)):
        compile(new,n,'exec')
        (e/('native_'+n+'.diff')).write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='original/'+n,tofile='candidate/'+n)))
        print('NATIVE_CANDIDATE_SHA256',n,sha(dest/n))
    assert sha(src/'_core.py')=='5ce2ab85dcc74f7eff58cd08cca9eb38b056e5966a9c5c9be93b560c15793ce0'
    assert sha(src/'api.py')=='e8da28bafb6e028f4a000ce0817895fdc6585b817a4ffa671ba7427c62d7e4fe'

if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
