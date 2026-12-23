"""Check exact intended Stage 1 checkpoint change and the unchanged original tree."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

def git(*args):
    return subprocess.check_output(['git',*args])

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main(parent,e,work,scope,mode):
    original=json.loads((e/'tracked_before.json').read_text())
    repair=json.loads((e/'doc_contract_repair.json').read_text())
    target=repair['path']
    assert original[target]==repair['original_sha256']
    checkpoint=work/'checkpoint'
    entries={scope+'/'+str(p.relative_to(checkpoint)):sha(p) for p in checkpoint.rglob('*') if p.is_file()}
    expected={**original,**entries,target:repair['corrected_sha256']}
    assert len(expected)==262+len(entries)
    assert set(Path(scope).rglob('*')) # scope exists
    actual_entries={str(p) for p in Path(scope).rglob('*') if p.is_file()}
    assert actual_entries==set(entries)
    names=git('ls-files','-z').decode().split('\0')[:-1]
    assert set(names)==set(expected),(set(names)-set(expected),set(expected)-set(names))
    for n,h in expected.items():
        p=Path(n)
        assert p.is_file() and not p.is_symlink() and sha(p)==h,n
        if mode in ('staged','committed'):
            assert hashlib.sha256(git('show',(':'+n) if mode=='staged' else 'HEAD:'+n)).hexdigest()==h,n
    args=['diff','--cached','--name-status','--no-renames','-z'] if mode=='staged' else ['diff','--name-status','--no-renames','-z',parent,'HEAD']
    rows=git(*args).decode().split('\0')[:-1]
    assert len(rows)%2==0
    assert dict(zip(rows[1::2],rows[::2]))=={target:'M',**{n:'A' for n in entries}}
    if mode=='committed':
        assert git('rev-parse','HEAD^').decode().strip()==parent
        assert not git('status','--porcelain=v1','--untracked-files=all')
    print('EXACT_'+mode.upper()+'_SCOPE=PASS one_test_modified '+str(len(entries))+' research_files_added')
if __name__=='__main__':
    main(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4],sys.argv[5])
