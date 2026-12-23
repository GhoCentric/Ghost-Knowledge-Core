"""Adjudicate prior native selection by evidence identity, not timing ranking."""
from pathlib import Path
import sys
import verify2a as a

def main(prior,work):
    a.verify_manifest(prior,23)
    q=a.read(prior/'qualification2a.json')
    want=dict(status='STAGE2A_BOUNDED_EVIDENCE_VERIFIED',head=a.HEAD,prior_manifest_verified=21,
              baseline=402,stage2a_tests=6,original_native_traces=6,candidate_native_traces=6,commands_each=193,
              stage_runs=64,scale_runs=64,attribution_runs=16,memory_passes=16,winner=None,commit=False,push=False,
              production_promotion=False,distribution_authorized=False,production_unchanged=True,game_unchanged=True,
              remote_verified=True,clean_worktree=True)
    for k,v in want.items(): assert type(q[k]) is type(v) and q[k]==v,k
    assert set(q['coverage'])=={'indexed.py','native_adapter.py','ghost_knowledge_native/api.py','ghost_knowledge_native/_core.py'}
    for row in q['coverage'].values():
        assert row['lines'][0]==row['lines'][1] and row['branches'][0]==row['branches'][1]
        assert not row['missing_lines'] and not row['missing_branches']
    a.baseline(prior/'baseline.xml')
    assert a.read(prior/'native_original.json')==a.read(prior/'native_candidate.json')
    for n in ('prepare_native.py','indexed.py','native_adapter.py','study2a.py','test_2a.py','verify2a.py','finish2a.py','PROTOCOL_2A.md'):
        assert a.sha(prior/'sources'/n)==a.sha(work/n),n
    for n in ('__init__.py','_core.py','api.py'):
        assert a.sha(prior/'sources/ghost_knowledge_native'/n)==a.sha(work/'ghost_knowledge_native'/n),n
    r=a.read(prior/'result2a.json')
    assert r['winner'] is None and r['stage_repeats']==8 and r['scale_repeats']==4
    assert set(r['stage'])=={'dynamic_fact_isolation','faction_rule_change'}
    assert set(r['scale'])=={'distributed_8','distributed_128','distributed_512','hub_512'}
    variants={'snapshot','indexed','native','conventional'}
    for name,c in r['stage'].items():
        assert set(c['raw'])==variants
        first={k:c['raw']['native'][0][k] for k in ('trace','counts','records')}
        for b,runs in c['raw'].items():
            assert len(runs)==8
            for sample in runs: assert {k:sample[k] for k in first}==first,name
    for name,c in r['scale'].items():
        assert set(c['raw'])==variants
        first=c['raw']['native'][0]['digest']
        for runs in c['raw'].values():
            assert len(runs)==4
            assert all(x['digest']==first for x in runs),name
    print('STAGE2A_PRIOR_MANIFEST_VERIFIED=23 NATIVE_RESEARCH_SELECTION=EXACT')

if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
