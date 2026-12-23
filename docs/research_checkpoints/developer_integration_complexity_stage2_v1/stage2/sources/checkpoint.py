"""Verify Stage 1 evidence and build an additive checkpoint outside the repo."""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET
import doc_contract_repair as repair

HEAD='28fa02bf6fed78af32d2c932d520a2f1a4a4bf62'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_text())

def dump(p,obj):
    p.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')

def safe(root,name):
    r=Path(name)
    assert not r.is_absolute() and '..' not in r.parts and r.parts,name
    p=root
    for part in r.parts:
        p=p/part
        assert not p.is_symlink(),name
    assert p.is_file() and p.resolve().is_relative_to(root.resolve()),name
    return p

def verify_baseline(p):
    suite=list(ET.parse(p).getroot().iter('testsuite'))
    assert len(suite)==1
    assert tuple(int(suite[0].attrib[k]) for k in ('tests','failures','errors','skipped'))==(402,0,0,0)
    assert len(list(suite[0].iter('testcase')))==402

def main(prior, repo, work, e):
    manifest=read(prior/'manifest.json')
    assert len(manifest)==28
    actual={str(p.relative_to(prior)) for p in prior.rglob('*') if p.is_file()}
    assert actual==set(manifest)|{'manifest.json'},(actual-set(manifest),set(manifest)-actual)
    for name,digest in manifest.items():
        assert sha(safe(prior,name))==digest,name
    q=read(prior/'qualification.json')
    expected=dict(status='STAGE1_BOUNDED_EVIDENCE_VERIFIED',coverage_gate='PASS',head=HEAD,
                  production_unchanged=True,game_unchanged=True,remote_verified=True,clean_worktree=True,
                  original_baseline_passed=401,original_baseline_failed=1,isolated_corrected_baseline=402,
                  repository_doc_test_repair_pending=True,native_traces=6,native_commands=193,study_tests=8,
                  winner=None,production_promotion=False,distribution_authorized=False,commit=False,push=False)
    for k,v in expected.items():
        assert q[k]==v and type(q[k]) is type(v),k
    cov=read(prior/'coverage.json')
    assert cov['meta']['branch_coverage'] is True
    for f in ('conventional_extended.py','ghost_extended.py','host_policy.py'):
        rows=[x for n,x in cov['files'].items() if Path(n).name==f]
        assert len(rows)==1
        row=rows[0]; s=row['summary']
        assert s['covered_lines']==s['num_statements'] and s['covered_branches']==s['num_branches']
        assert not row['missing_lines'] and not row['missing_branches']
        assert q['coverage'][f]['num_statements']==s['num_statements']
    assert set(q['coverage'])=={'conventional_extended.py','ghost_extended.py','host_policy.py'}
    verify_baseline(prior/'baseline.xml')
    repair.original_failure(prior/'baseline_original.xml')
    native=read(prior/'native_replay.json')
    assert len(native)==6 and sum(x['commands'] for x in native.values())==193
    result=read(prior/'result.json')
    assert result['repeats']==9 and result['winner'] is None
    assert result['production_promotion'] is False and result['distribution_authorized'] is False
    assert set(result['cases'])=={'baseline_frozen','baseline_regression_extended','multi_fact_change','rescue_transfer'}
    for name,c in result['cases'].items():
        for backend in ('ghost','conventional'):
            assert len(c['raw'][backend])==9
            for r in c['raw'][backend]:
                assert {k:r[k] for k in ('trace','counts','final_records')}==c['semantic'],name
    assert result['cases']['baseline_frozen']['semantic']==result['cases']['baseline_regression_extended']['semantic']
    # Compare retained Stage 1 source bytes to the exact embedded sources and frozen site copies.
    for name in ('corpus.py','host_policy.py','conventional_base.py','conventional_extended.py',
                 'ghost_base.py','ghost_extended.py','run_study.py','test_study.py','prepare.py','scope_check.py',
                 'doc_contract_repair.py','finish.py','PROTOCOL.md'):
        assert sha(prior/'sources'/name)==sha(work/name),name
    for b in ('ghost','conventional'):
        for key,suffix in [('base','base'),('extended','extended')]:
            assert result['sources'][b][key]['sha256']==sha(work/(b+'_'+suffix+'.py'))
    for n,s in result['sources']['preview_library'].items():
        assert s['sha256']==sha(work/'ghost_knowledge_preview'/n)
    # Apply the already independently verified correction only in the archived checkout first.
    shutil.copyfile(prior/'baseline_original.xml',e/'baseline_original.xml')
    repair.main(repo,e)
    assert sha(repo/repair.TEST)==read(prior/'doc_contract_repair.json')['corrected_sha256']
    assert (e/'isolated_doc_contract.patch').read_bytes()==(prior/'isolated_doc_contract.patch').read_bytes()
    # Publish intentionally selected safe research artifacts, not raw environment logs or backup tarball.
    dest=work/'checkpoint'
    dest.mkdir()
    for name in ('qualification.json','native_replay.json','coverage.json','isolated_doc_contract.patch','doc_contract_repair.json',
                 'ghost_change.diff','conventional_change.diff','ghost_canonical_change.diff','conventional_canonical_change.diff'):
        shutil.copyfile(prior/name,dest/name)
    shutil.copyfile(prior/'manifest.json',dest/'stage1_evidence_manifest.json')
    shutil.copytree(prior/'sources',dest/'sources')
    with (dest/'result.json.gz').open('xb') as out:
        with gzip.GzipFile(filename='',fileobj=out,mode='wb',mtime=0) as z:
            z.write((prior/'result.json').read_bytes())
    assert gzip.decompress((dest/'result.json.gz').read_bytes())==(prior/'result.json').read_bytes()
    (dest/'README.md').write_text("""# Developer integration complexity — Stage 1
Bounded exploratory comparison, not a human productivity study. Exact parent:
28fa02bf6fed78af32d2c932d520a2f1a4a4bf62.

Both backends passed the explicit expected-effects corpus and matched traces.
The original 401/402 suite had one stale README test from the public demo
update. The isolated corrected suite passed 402/402. This checkpoint includes
the same test-only correction in the repository; the original qualification
receipt is preserved, including its at-the-time pending-repair status.

The optimized Ghost preview has a smaller measured adapter but higher measured
runtime. The conventional implementation also transfers across the tested
domains. Ghost's existing library is not charged as newly authored adapter
code. Human developer effort, broader performance and product value remain
unmeasured or unproven. No aggregate winner, production promotion or package
distribution. See sources/PROTOCOL.md, result.json.gz and qualification.json.
Raw local logs and the full repository archive are retained on the owner's
device; they are not included here. Stage 2 is separately evaluated.
""")
    dump(dest/'manifest.json',{str(p.relative_to(dest)):sha(p) for p in sorted(dest.rglob('*')) if p.is_file()})
    print('STAGE1_EVIDENCE_VERIFIED=28 CHECKPOINT_BUILT')
if __name__=='__main__':
    main(*(Path(x) for x in sys.argv[1:]))
