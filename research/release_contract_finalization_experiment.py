"""Re-execute frozen evidence under a v4 white-box test facade, then exercise native v5."""
import copy
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
from research import release_candidate_v5 as m
from research import targeted_repair_experiment as prior
from research.migration_integrity_experiment import legacy_cases, legacy_projection, progress, load, RELEASE_SHA
from research.chronology_integrity_v2_experiment import replay
from research.structural_integrity_experiment import canonical

class V4Facade(m.KnowledgeWorld):
    SNAPSHOT_VERSION = 4

def sha(data):
    return hashlib.sha256(data).hexdigest()

def native(s, expected, release):
    original=canonical(s)
    supplied=copy.deepcopy(s)
    try:
        w=m.KnowledgeWorld.restore(supplied)
    except m.KnowledgeError:
        assert not expected
        assert canonical(supplied)==original
        return None
    assert expected
    snapshot=w.snapshot()
    assert snapshot['snapshot_version']==5
    assert canonical(m.KnowledgeWorld.restore(json.loads(canonical(snapshot))).snapshot())==canonical(snapshot)
    try:
        release.KnowledgeWorld.restore(copy.deepcopy(snapshot))
    except release.KnowledgeError as exc:
        assert 'unsupported snapshot version' in str(exc)
    else:
        raise AssertionError('old release accepted v5')
    assert canonical(supplied)==original
    return snapshot

def run(out, release_path):
    pinned=Path('research/compatibility_hot_path_reconciliation_v1_result.json')
    previous=json.loads(pinned.read_text())['targeted_replay']
    facade=SimpleNamespace(KnowledgeWorld=V4Facade,KnowledgeError=m.KnowledgeError,ActorView=m.ActorView)
    factory=prior.candidate_module
    try:
        prior.candidate_module=lambda *args: facade
        prior.run(out,release_path,Path(m.__file__))
    finally:
        prior.candidate_module=factory
    result=json.loads(out.read_text())
    assert result['counts']==previous['counts']
    assert result['chronology']==previous['chronology']
    assert result['targeted_gate'] and not result['assertion_failure_count']
    assert sha(release_path.read_bytes())==RELEASE_SHA
    release=load(release_path.read_text(),'finalization_release')
    counts=Counter()
    evidence=[]
    def check(s,accepted,group):
        actual=native(s,accepted,release)
        if actual is not None and type(s.get('snapshot_version')) is int and s['snapshot_version'] in (4,5):
            assert canonical(actual)==canonical(dict(s,snapshot_version=5))
        counts[group]+=1
        counts[group+'_accepted']+=actual is not None
        evidence.append(dict(group=group,input_sha256=sha(canonical(s).encode()),accepted=accepted,
                             output_sha256=None if actual is None else sha(canonical(actual).encode())))
        return actual
    rows=[json.loads(x) for x in out.with_suffix('.jsonl').open()]
    for row in rows:
        if row['family']=='structural':
            s=row['input']; accepted=row['actual']['status']=='accepted'
            actual=check(s,accepted,'structural_v4_input')
            if isinstance(s,dict) and type(s.get('snapshot_version')) is int and s['snapshot_version']==4:
                modified=dict(s,snapshot_version=5)
                assert check(modified,accepted,'structural_v5_input')==actual
        elif row['family']=='release_save':
            check(row['snapshot'],row['candidate_restore']['status']=='accepted','release_save')
        elif row['family'] in ('legacy_semantic','residual'):
            check(row['snapshot'],False,row['family'])
        elif row['family']=='collision':
            for h in row['histories']:
                check(h['snapshot'],True,'semantic_identity')
    for line in out.with_suffix('.chronology.jsonl').open():
        row=json.loads(line)
        if row['policy']!='targeted': continue
        s=row['snapshot']
        actual=check(s,row['accepted'],'chronology_v4_input')
        s5=dict(s,snapshot_version=5)
        assert check(s5,row['accepted'],'chronology_v5_input')==actual
        if row['reachable']:
            assert replay(m,s5,row['order'],restart=True)
            counts['native_v5_continuation']+=1
    for name,family,s in legacy_cases(release):
        actual=check(s,True,'synthetic_legacy')
        assert canonical(actual)==canonical(dict(legacy_projection(s),snapshot_version=5))
        old=progress(V4Facade.restore(s)); new=progress(m.KnowledgeWorld.restore(s))
        old['snapshot']['snapshot_version']=5
        assert canonical(old)==canonical(new)
        check(new['snapshot'],True,'synthetic_legacy_continuation')
    for plain_first in (False,True):
        row=prior.delivery_order(m,release,plain_first)
        assert row['passed'] and row['release_restore']['status']=='knowledge_error'
        counts['native_v5_delivery_order']+=1
    for row in prior.payload_checks(m):
        assert row['passed'],row
        counts['native_v5_payload']+=1
    for row in prior.report_retry_controls(m):
        assert row['passed'],row
        counts['native_v5_retry']+=1
    gameplay=prior.gameplay(m,'restrict')
    assert gameplay['passed']
    counts['native_v5_gameplay']=1
    assert counts['structural_v4_input']==1314 and counts['release_save']==13 and counts['release_save_accepted']==12
    assert counts['chronology_v4_input']==counts['chronology_v5_input']==2344
    assert counts['chronology_v4_input_accepted']==counts['chronology_v5_input_accepted']==counts['native_v5_continuation']==53
    assert counts['synthetic_legacy']==12 and counts['native_v5_payload']==768
    path=out.with_suffix('.version.jsonl')
    path.write_text(''.join(canonical(x)+'\n' for x in evidence))
    report=dict(experiment='release_contract_finalization_v1',counts=dict(counts),
                facade_counts_exact=True,facade_chronology_exact=True,
                candidate_sha256=sha(Path(m.__file__).read_bytes()),prior_sha256=sha(pinned.read_bytes()),
                raw_sha256=sha(path.read_bytes()),facade_result=result,
                contract=dict(snapshot_version=5,policy='restrict_graph',align='future_option',
                              identity='semantic_delivery_not_exact_request_audit',
                              direct_downgrade='unsupported',rollback='restore original backup; post-backup history is not preserved'),
                winner=None,production_authorized=False)
    out.with_suffix('.finalization.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('NATIVE_V5_COUNTS='+canonical(counts))
    print('VERSION_BOUNDARY_GATE=PASS FROZEN_FACADE_GATE=PASS')

if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
