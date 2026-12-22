"""Verify frozen artifacts and extract trusted copies in the isolated work area."""
from pathlib import Path
import ast
import hashlib
import json
import shutil
import sys

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main(repo, work):
    site=repo/'docs/signal-run'
    manifest=site/'manifest.json'
    if sha(manifest)!='6904e9f753bebc077c3eacddbd7fbcfa96d24ca42ba7d64babc7cefee0591469':
        raise ValueError('site manifest identity')
    m=json.loads(manifest.read_text())
    assert m['checkpoint']=='ee4dadc10efeedf65d74c6a3fae6b81156c217ab'
    assert len(m['files'])==14, len(m['files'])
    assert {p.name for p in site.iterdir()}==set(m['files'])|{'manifest.json'}
    for name,h in m['files'].items():
        assert Path(name).name==name and sha(site/name)==h,name
    adjudication=repo/'docs/research_checkpoints/optimized_candidate_adjudication_v1'
    if sha(adjudication/'manifest.json')!='eac354f10a7deb85c54d3e7d01780372db8b2434fe6d378623cfc50c69247f88':
        raise ValueError('adjudication manifest identity')
    prior=json.loads((adjudication/'manifest.json').read_text())
    for name,h in prior.items():
        assert Path(name).name==name and sha(adjudication/name)==h,name
    s=json.loads((adjudication/'adjudication_summary.json').read_text())
    assert s['candidate_core_sha256']==m['files']['python-engine-core.txt']
    assert s['candidate_api_sha256']==m['files']['python-engine-api.txt']
    assert s['production_promotion'] is False and s['distribution_authorized'] is False
    (work/'ghost_knowledge_preview').mkdir()
    mapping={'python-engine-core.txt':'ghost_knowledge_preview/_core.py',
             'python-engine-api.txt':'ghost_knowledge_preview/api.py',
             'python-engine-init.txt':'ghost_knowledge_preview/__init__.py',
             'python-conventional.txt':'conventional.py',
             'python-game.txt':'game.py',
             'python-session.txt':'session.py',
             'python-ui-model.txt':'ui_model.py',
             'python-browser-bridge.txt':'browser_bridge.py',
             'native_contract.json':'native_contract.json'}
    for src,dst in mapping.items():
        shutil.copyfile(site/src,work/dst)
    shutil.copyfile(work/'conventional.py',work/'conventional_base.py')
    source=(work/'game.py').read_text()
    classes=[n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=='Ghost']
    assert len(classes)==1
    (work/'ghost_base.py').write_text('from ghost_knowledge_preview import KnowledgeWorld, KnowledgeError\n\n'+ast.get_source_segment(source,classes[0])+'\n')
    assert sha(work/'ghost_base.py')=='75904f253107dcf0c1173831b9b60f432c86c3df85c2de5393bcd7f2a0ac9e71'
    print('FROZEN_SITE_AND_ADJUDICATION_MANIFESTS=PASS')

if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
