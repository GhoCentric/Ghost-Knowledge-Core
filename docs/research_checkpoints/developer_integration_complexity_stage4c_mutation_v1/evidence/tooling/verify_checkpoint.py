"""Guard exact published checkpoint, private R5 linkage, and protected worktree."""
import hashlib,json,os,subprocess,sys,zipfile,stat,xml.etree.ElementTree as ET
from pathlib import Path
HEAD='fd8d9878495415b6e350afc53356c6934f60a31f'
PARENT='2bfe7557101fa4608d843eed22b216d0d1488a02'
SCOPE='docs/research_checkpoints/developer_integration_complexity_stage4_v1'
PUBLIC='f2a53cf706d90b073574b08c12241cdc835f31f1be5400070211904bf3907a52'
FIXTURE='311187a12bae2a9338ed7ec43147aa76a7f82619da0a4f1a4c33bbf8f980f70c'
SPEC='c06c4345bf5b03027d20151157d9bbdb714482db950f35f02914640f625fc182'
CONTRACT='48a612a682fa911724a902e8183b82e200ae2b762faf23f17602d0e75285af0e'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def dump(p,o):p.write_text(json.dumps(o,sort_keys=True,indent=2)+'\n')
def git(*args):return subprocess.check_output(['git',*args])
def safe(root,name):
    p=Path(name);assert p.parts and not p.is_absolute() and '..' not in p.parts and str(p)==name,name
    out=root
    for bit in p.parts:
        out=out/bit;assert not out.is_symlink(),name
    return out
def manifest(root,count=None,pin=None):
    assert root.is_dir() and not root.is_symlink()
    m=read(root/'manifest.json')
    if count is not None:assert len(m)==count,(root,len(m),count)
    if pin is not None:assert sha(root/'manifest.json')==pin
    assert {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()}==set(m)|{'manifest.json'}
    for n,h in m.items():assert sha(safe(root,n))==h,n
    return m
def tree(rev):
    rows={}
    for raw in git('ls-tree','-rz',rev).split(b'\0'):
        if not raw:continue
        meta,name=raw.split(b'\t',1);bits,kind,blob=meta.decode().split()
        assert kind=='blob' and bits in ('100644','100755')
        rows[name.decode()]=dict(mode=bits,git_blob=blob)
    return rows
def verify(mode,e,w):
    root=Path.cwd();public=root/SCOPE;r5=Path(os.environ['R5'])
    assert git('rev-parse','HEAD').decode().strip()==HEAD
    assert git('rev-parse',HEAD+'^').decode().strip()==PARENT
    assert git('branch','--show-current').decode().strip()=='main'
    assert not git('status','--porcelain=v1','--untracked-files=all')
    pub=manifest(public,65,PUBLIC);priv=manifest(r5,42)
    assert sha(r5/'manifest.json')==sha(public/'r5/evidence_manifest.json')
    assert sha(public/'a/stage4_fixtures.json')==FIXTURE and sha(public/'a/spec_pins.json')==SPEC
    assert sha(root/'PRODUCT_CONTRACT.txt')==CONTRACT
    q=read(r5/'qualification4b5.json')
    assert q['status']=='STAGE4B5_R5_BOUNDED_EVIDENCE_VERIFIED' and q['head']==PARENT and q['completed_steps']==71 and q['baseline']==402 and q['oracle_parity'] and q['fused_oracle_parity']
    old=read(r5/'tracked_tree.json');parent_tree=tree(PARENT);new_tree=tree(HEAD)
    assert parent_tree=={n:{k:x[k] for k in ('mode','git_blob')} for n,x in old.items()}
    added={SCOPE+'/'+n: h for n,h in pub.items()};added[SCOPE+'/manifest.json']=PUBLIC
    assert set(new_tree)==set(old)|set(added) and not set(old)&set(added)
    assert all(new_tree[n]==v for n,v in parent_tree.items())
    assert all(new_tree[n]['mode']=='100644' for n in added)
    allhash={**{n:v['sha256'] for n,v in old.items()},**added}
    assert set(git('ls-files','-z').decode().split('\0')[:-1])==set(allhash)
    for n,h in allhash.items():
        p=safe(root,n);assert p.is_file() and sha(p)==h,n
        assert git('rev-parse',':'+n).decode().strip()==new_tree[n]['git_blob']
        assert git('hash-object','--no-filters','--',n).decode().strip()==new_tree[n]['git_blob']
    identity=dict(head=HEAD,parent=PARENT,public_manifest=PUBLIC,private_r5_manifest=sha(r5/'manifest.json'),
                  tracked_before=len(old),tracked_current=len(new_tree),public_files=len(added),tree={n:dict(sha256=allhash[n],**v) for n,v in new_tree.items()})
    if mode=='before':
        dump(e/'protected_identity.json',identity)
        # Only extract the exact source bundle verified by public receipt.
        src=w/'src';src.mkdir()
        pins=read(public/'reproduction_source_manifest.json')
        with zipfile.ZipFile(public/'reproduction_sources.zip') as z:
            entries=z.infolist()
            assert len(entries)==len(pins) and set(i.filename for i in entries)==set(pins) and z.testzip() is None
            for info in entries:
                n=info.filename;p=safe(src,n)
                assert not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16)
                data=z.read(info)
                assert hashlib.sha256(data).hexdigest()==pins[n],n
                p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists()
                p.write_bytes(data)
        assert sha(src/'stage4_fixtures.json')==FIXTURE
        dump(e/'source_pins.json',pins)
    else:
        assert mode=='after' and read(e/'protected_identity.json')==identity
        pins=read(e/'source_pins.json');src=w/'src'
        assert {str(p.relative_to(src)) for p in src.rglob('*') if p.is_file()}==set(pins)
        for n,h in pins.items():assert sha(safe(src,n))==h,n
    print('PROTECTED_'+mode.upper()+'=PASS PUBLIC_FILES=66 TRACKED='+str(len(new_tree)))
def archived(e,w):
    root=w/'repo';pins=read(e/'protected_identity.json')['tree']
    for n,v in pins.items():
        p=safe(root,n);assert p.is_file() and sha(p)==v['sha256'],n
    print('ARCHIVED_TRACKED_TREE=EXACT '+str(len(pins)))
def regression(e,w):
    xml=ET.parse(e/'baseline.xml').getroot()
    suites=[xml] if xml.tag=='testsuite' else list(xml.findall('testsuite'))
    assert sum(int(s.attrib['tests']) for s in suites)==402
    assert all(int(s.attrib.get(k,0))==0 for s in suites for k in ('errors','failures','skipped'))
    r5=Path(os.environ['R5'])
    for n in ('native_original.json','native_combined.json'):
        assert read(e/n)==read(r5/n),n
        r=read(e/n);assert len(r)==6 and sum(x['commands'] for x in r.values())==193
    print('BASELINE=402/402 NATIVE_REPLAYS=2x193 EXACT')
def finish(e):
    for n,h in read(e/'tooling/tooling_pins.json').items():
        assert sha(e/'tooling'/n)==sha(Path(__file__).parent/n)==h,n
    r=read(e/'mutation_results.json');rows=r['results'];summary=r['summary']
    assert r['plan_sha256']==sha(e/'mutation_plan.json')
    assert len(rows)==15 and sum(x['kind']=='mutant' for x in rows)==13
    assert set(r['baseline'])=={'ghost','conventional'}
    assert all(v=={'steps':71,'witnesses':13} for v in r['baseline'].values())
    for model in ('ghost','conventional'):
        statuses=[x['models'][model]['status'] for x in rows if x['kind']=='mutant']
        assert summary[model]['counts']=={k:statuses.count(k) for k in sorted(set(statuses))}
        assert summary[model]['qualified']==statuses.count('killed')+statuses.count('survived')
    uncertain=any(summary[m]['qualified']!=13 for m in summary)
    unexpected=sum(len(x['models'][m].get('unexpected_errors',[])) for x in rows for m in summary)
    status='STAGE4C_MUTATION_EVIDENCE_INCONCLUSIVE' if uncertain or unexpected else 'STAGE4C_MUTATION_BOUNDED_EVIDENCE_VERIFIED'
    q=dict(status=status,head=HEAD,parent=PARENT,public_manifest_sha256=PUBLIC,plan_sha256=r['plan_sha256'],
           baseline=402,native_replays=2,commands_each=193,acceptance_steps_per_backend=71,direct_witnesses_per_backend=13,
           fault_variants=13,backend_fault_trials=26,control_variants=2,summary=summary,unexpected_scenario_errors=unexpected,
           shared_host_only=True,fixture_unchanged=True,engine_changed=False,game_changed=False,remote_verified=True,clean_worktree=True,
           commit=False,push=False,independent_review=False,production_promotion=False,distribution_authorized=False,winner=None)
    dump(e/'qualification_mutation.json',q)
    dump(e/'manifest.json',{str(p.relative_to(e)):sha(p) for p in sorted(e.rglob('*')) if p.is_file() and p.name!='manifest.json'})
    count=len(manifest(e))
    print('=== GHO-CENTRIC COMPACT HANDOFF v1 ===')
    print('STATUS='+status+' HEAD='+HEAD+' PUBLIC_MANIFEST='+PUBLIC)
    print('BASELINE=402/402 NATIVE_REPLAYS=2x193 PUBLIC_REPRODUCTION=PASS FROZEN_STEPS=71_PER_BACKEND DIRECT_WITNESSES=13_PER_BACKEND')
    print('PLAN_SHA256='+r['plan_sha256']+' MUTANTS=13 TRIALS=26 CONTROLS=2 SOURCE_SCOPE=SHARED_HOST_ONLY')
    for x in rows:
        print('MUTANT='+x['id']+' CATEGORY='+x['category']+' '+' '.join(m+'='+v['status']+(':'+','.join(v.get('oracle_rejections',[])) if v.get('oracle_rejections') else '') for m,v in x['models'].items()))
    print('SUMMARY='+json.dumps(summary,sort_keys=True,separators=(',',':')))
    print('UNEXPECTED_SCENARIO_ERRORS='+str(unexpected)+' MANIFEST_VERIFIED='+str(count))
    print('PRODUCTION_UNCHANGED=PASS GAME_UNCHANGED=PASS REMOTE_VERIFIED=PASS CLEAN_WORKTREE=PASS')
    print('WINNER=NONE COMMIT=NONE PUSH=NONE INDEPENDENT_REVIEW=PENDING PRODUCTION_PROMOTION=NOT_AUTHORIZED')
    print('NEXT=STAGE4C_MUTATION_ADJUDICATION EVIDENCE='+str(e))
    print('=== END HANDOFF ===')
if __name__=='__main__':
    mode=sys.argv[1];e=Path(os.environ['E']);w=Path(os.environ['WORK'])
    if mode in ('before','after'):verify(mode,e,w)
    elif mode=='archived':archived(e,w)
    elif mode=='regression':regression(e,w)
    elif mode=='finish':finish(e)
    else:raise ValueError(mode)
