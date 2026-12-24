"""Offline reproduction of the retained Stage 4C mutation experiment."""
import hashlib,json,os,subprocess,sys,tempfile,zipfile,stat
from pathlib import Path
PLAN='5799e2f70caf2f3f5103fbc10a4a56a4c0bae329c65c66d9d13f50d5a7d3f6e3'
PUBLIC='f2a53cf706d90b073574b08c12241cdc835f31f1be5400070211904bf3907a52'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def safe(root,n):
    p=Path(n);assert p.parts and not p.is_absolute() and '..' not in p.parts and str(p)==n,n
    for x in p.parts:
        root=root/x;assert not root.is_symlink(),n
    return root
def verify(root,pin=None):
    assert root.is_dir() and not root.is_symlink()
    if pin:assert sha(root/'manifest.json')==pin
    m=read(root/'manifest.json')
    assert {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()}==set(m)|{'manifest.json'}
    for n,h in m.items():assert sha(safe(root,n))==h,n
    return m
def run(here,prior):
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONHASHSEED='0')
    env.pop('PYTHONPATH',None);env.pop('PYTHONOPTIMIZE',None)
    verify(here);verify(prior,PUBLIC)
    selection=read(here/'selection.json')
    original=read(here/'evidence_manifest.json')
    assert len(original)==60 and sha(here/'evidence_manifest.json')==selection['original_manifest_sha256']
    assert set(selection['included'])|set(selection['omitted'])==set(original) and not set(selection['included'])&set(selection['omitted'])
    for n in selection['included']:assert sha(safe(here/'evidence',n))==original[n],n
    assert sha(here/'evidence/mutation_plan.json')==PLAN
    pins=read(prior/'reproduction_source_manifest.json')
    tools=here/'evidence/tooling'
    for n,h in read(tools/'tooling_pins.json').items():assert sha(safe(tools,n))==h,n
    work=Path(tempfile.mkdtemp(prefix='gkc_mutation_public_reproduction_'))
    src=work/'src';src.mkdir();mut=work/'mutants';mut.mkdir();out=work/'results';out.mkdir()
    with zipfile.ZipFile(prior/'reproduction_sources.zip') as z:
        infos=z.infolist();assert len(infos)==len(pins) and set(x.filename for x in infos)==set(pins) and z.testzip() is None
        for info in infos:
            n=info.filename;p=safe(src,n);assert not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16)
            data=z.read(info);assert hashlib.sha256(data).hexdigest()==pins[n],n
            p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    subprocess.run([sys.executable,'-B','reproduce4.py',str(prior)],cwd=src,env=env,check=True)
    for model in ('original','combined'):
        name='native_'+model+'.json'
        subprocess.run([sys.executable,'-B','replay3.py',model,str(out/name)],cwd=src,env=env,check=True)
        assert read(out/name)==read(here/'evidence'/name),name
    subprocess.run([sys.executable,'-B',str(tools/'run_mutations.py'),str(src),str(mut),str(out),PLAN],env=env,check=True)
    names=selection['reproduced_mutation_files'];assert len(names)==47
    assert set(p.name for p in out.iterdir())==set(names)|{'native_original.json','native_combined.json'}
    for n in names:assert sha(out/n)==sha(here/'evidence'/n),n
    assert {str(p.relative_to(src)) for p in src.rglob('*') if p.is_file()}==set(pins)
    for n,h in pins.items():assert sha(safe(src,n))==h,n
    print('PUBLIC_MUTATION_REPRODUCTION=47/47_BYTE_EXACT NATIVE=2_EXACT OUTPUT='+str(out))
if __name__=='__main__':
    assert len(sys.argv) in (1,2)
    here=Path(__file__).resolve().parent
    prior=Path(sys.argv[1]).resolve() if len(sys.argv)==2 else here.parent/'developer_integration_complexity_stage4_v1'
    run(here,prior)
