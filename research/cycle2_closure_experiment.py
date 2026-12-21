"""Matched frozen operational replay and actual-release copy-only migration evidence."""
import gc
import json
import os
import sys
from pathlib import Path
from dataclasses import asdict
from research import release_candidate_v5 as prior
from research import cycle2_closure_candidate as candidate
from research import cycle2_preview_migration as migration
from research.operational_gameplay import PROFILES, run, fingerprint
from research.operational_bottleneck import measured_run
from research.migration_integrity_experiment import load, RELEASE_SHA
import hashlib

def main(out, previous):
    old={r['profile']['name']:r for r in previous['profiles']}
    rows=[]
    for i,p in enumerate(PROFILES):
        expected=old[p.name]['semantic']
        assert asdict(p)==old[p.name]['profile']
        modes=[('prior',prior.KnowledgeWorld),('closure',candidate.KnowledgeWorld)]
        if i%2: modes.reverse()
        runs=[]
        for rep,order in enumerate((modes,modes[::-1])):
            for name,cls in order:
                gc.collect()
                r=run(cls,p)
                assert r['semantic']==expected,(p.name,name)
                runs.append(dict(mode=name,repeat=rep,**r))
        # Reuse remains a private workload adapter, not public preview API.
        for mode,reuse in (('closure_direct',False),('closure_coalesced',True)):
            gc.collect()
            r=measured_run(candidate.KnowledgeWorld,p,reuse)
            assert r['semantic']==expected
            calls=r['attribution']['operations']
            views=p.frames*(p.queries+2*p.incidents)
            assert calls['view_build']['count']+calls.get('view_reuse',{}).get('count',0)==views
            runs.append(dict(mode=mode,repeat=0,**r))
        row=dict(profile=asdict(p),semantic_sha256=fingerprint(expected),runs=runs)
        rows.append(row)
        print('PROFILE='+p.name+' MATCHED_SEMANTIC=PASS',flush=True)
        (out/'operational_raw.json').write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n')
    release_bytes=(out/'release_core.py').read_bytes()
    assert hashlib.sha256(release_bytes).hexdigest()==RELEASE_SHA
    mod=load(release_bytes.decode(),'cycle2_closure_actual_release')
    w=mod.KnowledgeWorld()
    w.fact('f',subject='s',predicate='p',value=1)
    a=w.observe('a','f',details={'x':1.0}); w.report('a','b',a)
    raw=migration.encode(w.snapshot())
    src=out/'migration_original_v4.json'; dst=out/'migration_screened_v5.json'
    src.write_bytes(raw)
    proof=migration.copy_v4(src,dst)
    assert src.read_bytes()==raw
    upgraded=candidate.KnowledgeWorld.restore(json.loads(dst.read_bytes()))
    before=upgraded.snapshot()
    upgraded.observe('c','f',details={'x':2})
    assert candidate.KnowledgeWorld.restore(upgraded.snapshot()).snapshot()==upgraded.snapshot()
    try: mod.KnowledgeWorld.restore(upgraded.snapshot())
    except mod.KnowledgeError: pass
    else: raise AssertionError('old reader accepted native V5')
    backup=mod.KnowledgeWorld.restore(json.loads(raw))
    assert len(backup.snapshot()['records'])==len(before['records'])==2
    proof.update(post_backup_records=1,rollback_preserves_post_backup=False)
    (out/'migration_proof.json').write_text(json.dumps(proof,sort_keys=True,indent=2)+'\n')
    print('FRESH_AND_COPY_ONLY_V4=PASS OLD_READER_REJECTS_V5=PASS',flush=True)

if __name__=='__main__':
    main(Path(os.environ['EVIDENCE']),json.loads(Path('research/operational_gameplay_qualification_v1_result.json').read_text()))
