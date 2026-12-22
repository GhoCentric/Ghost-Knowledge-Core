import hashlib
import json
from pathlib import Path
import subprocess
import sys

def git(*args):
    return subprocess.check_output(['git',*args])

def main(revision, out, mode):
    repo=Path.cwd()
    tree={}
    for row in git('ls-tree','-rz',revision).split(b'\0'):
        if not row:
            continue
        meta,name=row.split(b'\t',1)
        perms,kind,sha=meta.decode().split()
        name=name.decode()
        path=repo/name
        assert kind=='blob' and perms in ('100644','100755'),name
        assert path.is_file() and not path.is_symlink() and path.resolve()==repo.resolve()/name,name
        assert git('rev-parse',':'+name).decode().strip()==sha,name
        assert git('hash-object','--no-filters','--',name).decode().strip()==sha,name
        tree[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    assert len(tree)==262,len(tree)
    if mode=='before':
        out.write_text(json.dumps(tree,sort_keys=True,indent=2)+'\n')
    elif mode=='after':
        assert json.loads(out.read_text())==tree
    else:
        raise ValueError(mode)
    print('TRACKED_SCOPE_'+mode.upper()+'=PASS 262')

if __name__=='__main__':
    main(sys.argv[1],Path(sys.argv[2]),sys.argv[3])
