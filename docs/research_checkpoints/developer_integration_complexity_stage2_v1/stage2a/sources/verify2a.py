"""Exact prior ledger, current checkpoint scope, and frozen-source verification."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

HEAD='423c096b07f993f2d03b73b361a0834cb1480bf6'
PARENT='28fa02bf6fed78af32d2c932d520a2f1a4a4bf62'
SCOPE='docs/research_checkpoints/developer_integration_complexity_stage1_v1'
TEST='tests/test_product_entrypoint_docs.py'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text())
def git(*a): return subprocess.check_output(['git',*a])

def verify_manifest(root,count=None):
    m=read(root/'manifest.json')
    if count is not None: assert len(m)==count,len(m)
    assert {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()}==set(m)|{'manifest.json'}
    for name,h in m.items():
        rel=Path(name)
        assert not rel.is_absolute() and '..' not in rel.parts and rel.parts
        p=root
        for part in rel.parts:
            p=p/part
            assert not p.is_symlink(),name
        assert p.is_file() and p.resolve().is_relative_to(root.resolve()) and sha(p)==h,name
    return m

def baseline(p):
    suites=list(ET.parse(p).getroot().iter('testsuite'))
    assert len(suites)==1
    assert tuple(int(suites[0].attrib[k]) for k in ('tests','failures','errors','skipped'))==(402,0,0,0)
    assert len(list(suites[0].iter('testcase')))==402

def prior_check(prior,work):
    verify_manifest(prior,21)
    q=read(prior/'stage2_qualification.json')
    expected=dict(status='STAGE2_BOUNDED_EVIDENCE_VERIFIED',head=HEAD,stage1_checkpoint_pushed=True,
                  readme_test_repaired=True,baseline=402,native_traces=6,native_commands=193,
                  stage2_tests=4,stage1_regression_cases=4,stage2_profiles=2,paired_runs=18,individual_runs=36,
                  candidate_unchanged=True,production_unchanged=True,game_unchanged=True,remote_verified=True,
                  winner=None,distribution_authorized=False,production_promotion=False,stage2_pushed=False)
    for k,v in expected.items(): assert type(q[k]) is type(v) and q[k]==v,k
    assert set(q['coverage'])=={'ghost_stage2.py','conventional_stage2.py','policy_stage2.py'}
    for v in q['coverage'].values():
        assert v['lines'][0]==v['lines'][1] and v['branches'][0]==v['branches'][1]
        assert not v['missing_lines'] and not v['missing_branches']
    baseline(prior/'baseline.xml')
    r=read(prior/'stage2_result.json')
    assert r['winner'] is None and r['repeats']==9
    assert set(r['cases'])=={'dynamic_fact_isolation','faction_rule_change'}
    for name,c in r['cases'].items():
        for b in ('ghost','conventional'):
            assert len(c['raw'][b])==9
            for sample in c['raw'][b]:
                assert {k:sample[k] for k in ('trace','counts','records')}==c['semantic'],name
    for n in ('ghost_stage2.py','conventional_stage2.py','policy_stage2.py','stage2_corpus.py','stage2_run.py','test_stage2.py','PROTOCOL_STAGE2.md','checkpoint.py','scope_commit.py','finalize_stage2.py'):
        assert sha(prior/'sources'/n)==sha(work/n),n
    assert len(read(prior/'native_replay.json'))==6
    print('STAGE2_MANIFEST_VERIFIED=21 SOURCE_AND_ORACLE_IDENTITY=PASS')

def scope(prior,e,mode):
    assert git('rev-parse','HEAD').decode().strip()==HEAD
    assert git('rev-parse','HEAD^').decode().strip()==PARENT
    before=read(prior/'tracked_before.json')
    assert len(before)==262
    cp=Path(SCOPE)
    m=verify_manifest(cp)
    additions={SCOPE+'/'+n:h for n,h in m.items()}
    additions[SCOPE+'/manifest.json']=sha(cp/'manifest.json')
    repair=read(prior/'doc_contract_repair.json')
    assert before[TEST]==repair['original_sha256']
    expected={**before,**additions,TEST:repair['corrected_sha256']}
    assert len(expected)==262+len(additions)
    actual={}
    for row in git('ls-tree','-rz',HEAD).split(b'\0'):
        if not row: continue
        meta,name=row.split(b'\t',1); perms,kind,blob=meta.decode().split(); n=name.decode()
        p=Path(n)
        assert kind=='blob' and perms in ('100644','100755') and p.is_file() and not p.is_symlink()
        assert p.resolve()==Path.cwd()/p
        assert git('rev-parse',':'+n).decode().strip()==blob,n
        assert git('hash-object','--no-filters','--',n).decode().strip()==blob,n
        actual[n]=sha(p)
    assert actual==expected
    assert not git('status','--porcelain=v1','--untracked-files=all')
    ledger=e/'tracked_before.json'
    if mode=='before': ledger.write_text(json.dumps(actual,sort_keys=True,indent=2)+'\n')
    elif mode=='after': assert read(ledger)==actual
    else: raise ValueError(mode)
    print('TRACKED_SCOPE_'+mode.upper()+'=PASS '+str(len(actual)))

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='prior': prior_check(Path(sys.argv[2]),Path(sys.argv[3]))
    else: scope(Path(sys.argv[2]),Path(sys.argv[3]),mode)
