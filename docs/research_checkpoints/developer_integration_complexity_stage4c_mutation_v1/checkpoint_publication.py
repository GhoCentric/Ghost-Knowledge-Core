"""Verify retained mutation evidence, build a selected research publication, enforce add-only Git scope."""
import os,sys,shutil,hashlib,statistics
from pathlib import Path
from verify_checkpoint import HEAD,PUBLIC,SCOPE as PRIOR_SCOPE,sha,read,dump,manifest,git,safe,tree,regression
PLAN='5799e2f70caf2f3f5103fbc10a4a56a4c0bae329c65c66d9d13f50d5a7d3f6e3'
SCOPE='docs/research_checkpoints/developer_integration_complexity_stage4c_mutation_v1'
MODELS=('ghost','conventional')
IDS=[f'M{i:02}' for i in range(1,14)]
CONTROL_IDS=['C01','C02']
def raw_names():
    return sorted(['mutation_plan.json','mutation_results.json']+[f'{i}.diff' for i in IDS+CONTROL_IDS]+[f'{i}_{m}.json' for i in ['baseline',*IDS,'C01'] for m in MODELS])
def prior(r,e,w,mode):
    m=manifest(r,60)
    assert sha(r/'mutation_plan.json')==PLAN
    assert read(r/'protected_identity.json')==read(e/'protected_identity.json')
    assert read(r/'source_pins.json')==read(e/'source_pins.json')
    pins=read(r/'tooling/tooling_pins.json');assert pins==read(e/'tooling/tooling_pins.json')
    assert set(pins)=={'catalog.py','witness.py','worker.py','run_mutations.py','verify_checkpoint.py'}
    for n,h in pins.items():assert sha(r/'tooling'/n)==sha(w/'tooling'/n)==h,n
    result=read(r/'mutation_results.json')
    wanted={b:dict(attempted=13,counts={'killed':13},kill_fraction=1.0,qualified=13) for b in MODELS}
    assert result['summary']==wanted and result['winner'] is None and result['plan_sha256']==PLAN
    assert result['baseline']=={b:dict(steps=71,witnesses=13) for b in MODELS}
    plan=read(r/'mutation_plan.json');rows=result['results']
    assert [x['id'] for x in plan]==[x['id'] for x in rows]==IDS+CONTROL_IDS
    # Recompute classifications directly from retained raw worker output,
    # independently of the aggregate summary (same classification contract).
    detections={b:{} for b in MODELS}
    for spec,row in zip(plan,rows):
        ident=row['id'];assert row['target']==spec['file'] and row['before_sha256']==spec['before_sha256'] and row['after_sha256']==spec['after_sha256']
        assert row['category']==spec['category'] and row['kind']==spec['kind']
        for b in MODELS:
            x=row['models'][b]
            if ident=='C02':
                assert x['status']=='invalid_control_rejected' and type(x['line']) is int
                assert not (r/f'{ident}_{b}.json').exists()
                continue
            raw=read(r/f'{ident}_{b}.json')
            assert raw['model']==b and len(raw['scenarios'])==5 and len(raw['witnesses'])==13
            witness=raw['witnesses'][spec['witness']];assert witness==x['witness'] and witness['expected']==spec['expected']
            assert not x['unexpected_errors'] and all(v['kind']!='unexpected_error' for v in raw['scenarios'].values())
            rejects=[n for n,v in raw['scenarios'].items() if v['kind'] in ('oracle_rejection','valid_save_rejected')]
            assert rejects==x['oracle_rejections']
            if ident=='C01':
                assert x['status']=='equivalent_control_pass' and not rejects and all(v['kind']=='match' for v in raw['witnesses'].values())
            else:
                assert x['status']=='killed' and witness['kind']=='violation' and witness['actual']!=witness['expected'] and rejects
                for n in rejects:detections[b][n]=detections[b].get(n,0)+1
    assert detections=={b:{'combined_restore':11,'expiry_boundary':3,'fact_revocation':3,'faction_change':2,'local_withdrawal':2} for b in MODELS}
    for b in MODELS:
        raw=read(r/f'baseline_{b}.json');assert raw['model']==b
        assert all(v['kind']=='pass' for v in raw['scenarios'].values()) and sum(v['steps'] for v in raw['scenarios'].values())==71
        assert len(raw['witnesses'])==13 and all(x['kind']=='match' and x['expected']==x['actual'] for x in raw['witnesses'].values())
    q=read(r/'qualification_mutation.json')
    expected=dict(status='STAGE4C_MUTATION_BOUNDED_EVIDENCE_VERIFIED',head=HEAD,parent='2bfe7557101fa4608d843eed22b216d0d1488a02',public_manifest_sha256=PUBLIC,plan_sha256=PLAN,baseline=402,native_replays=2,commands_each=193,acceptance_steps_per_backend=71,direct_witnesses_per_backend=13,fault_variants=13,backend_fault_trials=26,control_variants=2,summary=wanted,unexpected_scenario_errors=0,shared_host_only=True,fixture_unchanged=True,engine_changed=False,game_changed=False,remote_verified=True,clean_worktree=True,commit=False,push=False,independent_review=False,production_promotion=False,distribution_authorized=False,winner=None)
    assert q==expected
    regression(r,w) # validate historic baseline XML and native data against R5 unchanged
    identity=dict(manifest_sha256=sha(r/'manifest.json'),plan_sha256=PLAN,results_sha256=sha(r/'mutation_results.json'),entries=len(m),detections=detections)
    if mode=='before':dump(e/'retained_mutation_identity.json',identity)
    elif mode=='after':
        assert read(e/'retained_mutation_identity.json')==identity
        for n in raw_names():assert sha(r/n)==sha(e/n),n
        for n in ('native_original.json','native_combined.json'):assert sha(r/n)==sha(e/n),n
        print('RETAINED_MUTATION_REPLAY=47/47_BYTE_EXACT NATIVE=2_EXACT')
    else:raise ValueError(mode)
def copy(src,dst):
    assert not dst.exists() and src.is_file() and not src.is_symlink()
    dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
    assert sha(src)==sha(dst)
def archive(r,e,w):
    dest=w/'publication';dest.mkdir()
    m=manifest(r,60)
    # Strict explicit allowlist: raw synthetic outputs, diffs, plan, receipt,
    # source manifests, native synthetic trace digests, exact tooling.
    included=raw_names()+['qualification_mutation.json','native_original.json','native_combined.json','source_pins.json','tooling/tooling_pins.json']
    included+=['tooling/'+n for n in read(r/'tooling/tooling_pins.json')]
    assert len(included)==57 and len(set(included))==57
    for n in sorted(included):
        assert n in m;copy(safe(r,n),dest/'evidence'/n)
    copy(r/'manifest.json',dest/'evidence_manifest.json')
    assert set(m)-set(included)=={'baseline.xml','protected_identity.json','run.log'}
    dump(dest/'selection.json',dict(original_manifest_sha256=sha(r/'manifest.json'),included=sorted(included),omitted=sorted(set(m)-set(included)),reproduced_mutation_files=raw_names(),public_parent=HEAD,public_parent_manifest=PUBLIC))
    copy(w/'tooling/reproduce_mutation.py',dest/'reproduce_mutation.py')
    copy(w/'tooling/publish.py',dest/'checkpoint_publication.py')
    (dest/'README.md').write_text("""# Developer integration complexity — Stage 4C mutation checkpoint

This is an additive research-only checkpoint, not production promotion, commercial validation, or independent certification.

- Frozen Stage 4A specification and 71 acceptance steps unchanged; parent checkpoint: `fd8d9878495415b6e350afc53356c6934f60a31f`.
- 13 single-fault variants across ten predeclared categories, each applied to shared host source and tested against both backends. All 26 qualified backend-fault trials were detected by the unchanged frozen acceptance runner. Zero unexpected scenario errors.
- Direct contract witnesses confirmed manifestations of each defect separately; these were authored by the same development workflow, not independent human reviewers, and were not counted as frozen-suite kills.
- One algebraically equivalent control passed on both backends. One syntactically invalid control was excluded before execution; neither is in the scored denominator.
- Combined restoration detected 11/13 mutations per backend; categories and scenario counts overlap. Three persistence faults were detected by the existing valid-save roundtrip rejection, not by silent corrupted-state analysis.
- No backend-specific defect sensitivity, exhaustive fault detection, developer-effort reduction, or product superiority is established. No winner.
- The initial v1 phone script stopped during Phase 0 because of a generated newline escape; v2 fixed only that packaging fault and used the unchanged mutation plan. The failed attempt remains private on the owner's device.
- Historical qualification receipts preserve their original private-stage authorization flags; this checkpoint is a later research-publication authorization.

## Reproduce offline

From a complete checkout containing this directory and its Stage 4 sibling, run:

```bash
python -B docs/research_checkpoints/developer_integration_complexity_stage4c_mutation_v1/reproduce_mutation.py
```

The runner hash-verifies both checkpoints and the frozen source bundle, reruns the original 71 steps and supplemental tests, regenerates two native trace digest sets, then recreates the 13 mutants and two controls in fresh isolated directories. It compares all 47 regenerated mutation artifacts with the original retained bytes and checks the two native traces. No Git changes, telemetry collection, or external network calls are made during this reproduction. A changed Python version may produce diagnostic metadata differences; report any mismatch rather than replacing historic results.

The full original private manifest and selection ledger preserve provenance. The 57 selected files include original raw results and diffs, exact tooling, source pins, native digest evidence and qualification. The remaining three files (local run log, JUnit XML and full repository tree inventory) are not published. Full baseline regression was 402/402 on the owner's device. The evidence does not constitute an independent review.

See REVIEW_REQUEST.md for the proposed independent review scope.
""")
    (dest/'REVIEW_REQUEST.md').write_text("""# Independent review request — Stage 4 comparative maintenance and mutation study

Review the Stage 4 sibling checkpoint and this mutation checkpoint together. Treat all author claims as hypotheses; do not modify production or authorize release. Start by verifying the manifests, original fixture hashes and exact source archive. Reproduce the frozen acceptance and mutation artifacts using the supplied runner. Record environment, commands, outcomes and mismatches; do not silently regenerate expected results.

## Technical review questions

1. Does the frozen acceptance contract match the product contract at the pinned research parent? Are ownership, lifetime, provenance, local withdrawal, faction policies, retries and trusted same-version restore correctly represented?
2. Is the conventional comparator competent and matched? Are the shared host changes correctly counted once, with reusable backend complexity, strict-validator differences and tests/tooling separated? Are original workload measurements and paired ratios interpreted correctly?
3. Does each mutant actually violate the declared contract? Independently construct counterexamples and challenge the witness. Verify that the frozen suite, not the new witness, detected each fault. Check assertion classification, error treatment, controls and denominators.
4. Investigate potential common-mode bugs, missing runtime branches, oracle omissions and backend-specific defects not addressed by shared-host mutants. For persistence, distinguish rejecting a valid snapshot from silently accepting a damaged state; design adversarial checks that would expose the latter without weakening the production contract.
5. Challenge the product inference: these five requests required no backend-specific Stage 4 additions, actual human developer effort was not measured, and the shared-host mutant trials cannot distinguish backend reliability. Identify a bounded future experiment that might reveal real architectural differentiation, without weakening the conventional alternative.

## Requested deliverable

Provide severity-ranked findings with precise source/fixture references, independent reproduction evidence, counterexamples where justified, methodology limitations, and a bounded verdict. Separate demonstrated defects from hypotheses, coverage limits and design trade-offs. Include both positive and negative evidence. No manufactured criticisms, no aggregate winner, no production promotion. Independent review is pending until an outside reviewer actually completes this work.
""")
    dump(dest/'manifest.json',{str(p.relative_to(dest)):sha(p) for p in sorted(dest.rglob('*')) if p.is_file()})
    manifest(dest)
    print('RESEARCH_PUBLICATION_FILES='+str(len(read(dest/'manifest.json'))+1)+' SELECTED_EVIDENCE=57 ORIGINAL_MANIFEST=60')
def check_scope(e,w,mode):
    old=read(e/'protected_identity.json')['tree'];dest=w/'publication'
    manifest(dest)
    additions={SCOPE+'/'+str(p.relative_to(dest)):sha(p) for p in dest.rglob('*') if p.is_file()}
    assert not set(old)&set(additions)
    allhash={**{n:x['sha256'] for n,x in old.items()},**additions}
    assert set(git('ls-files','-z').decode().split('\0')[:-1])==set(allhash)
    for n,h in allhash.items():
        p=safe(Path.cwd(),n);assert sha(p)==h,n
        assert hashlib.sha256(git('show',(':' if mode=='staged' else 'HEAD:')+n)).hexdigest()==h,n
    args=['diff','--cached','--name-status','--no-renames','-z'] if mode=='staged' else ['diff','--name-status','--no-renames','-z',HEAD,'HEAD']
    rows=git(*args).decode().split('\0')[:-1]
    assert len(rows)==2*len(additions) and dict(zip(rows[1::2],rows[::2]))=={n:'A' for n in additions}
    if mode=='staged':
        modes={r.split(b'\t',1)[1].decode():r.split(b' ',1)[0].decode() for r in git('ls-files','--stage','-z').split(b'\0') if r}
    else:
        assert mode=='committed' and git('rev-parse','HEAD^').decode().strip()==HEAD
        assert not git('status','--porcelain=v1','--untracked-files=all')
        modes={n:x['mode'] for n,x in tree('HEAD').items()}
    assert all(modes[n]==x['mode'] for n,x in old.items())
    assert all(modes[n]=='100644' for n in additions)
    print('EXACT_'+mode.upper()+'_ADD_ONLY_SCOPE=PASS '+str(len(additions)))
def finish(r,e,w):
    dest=w/'publication';manifest(dest);assert manifest(r,60)
    ret=read(e/'retained_mutation_identity.json');assert sha(r/'manifest.json')==ret['manifest_sha256']
    assert read(dest/'selection.json')['original_manifest_sha256']==ret['manifest_sha256']
    n=len(read(dest/'manifest.json'))+1
    q=dict(status='STAGE4C_MUTATION_CHECKPOINT_PUSHED',head=os.environ['NEW_HEAD'],parent=HEAD,source_public_manifest=PUBLIC,
           mutation_plan_sha256=PLAN,mutation_manifest_sha256=ret['manifest_sha256'],public_manifest_sha256=sha(dest/'manifest.json'),public_files=n,
           replay_files=47,selected_evidence=57,baseline=402,native_replays=2,mutation_trials=26,killed=26,controls=2,independent_review='pending',
           production_unchanged=True,game_unchanged=True,push=True,production_promotion=False,winner=None)
    dump(e/'publication_receipt.json',q)
    dump(e/'manifest.json',{str(p.relative_to(e)):sha(p) for p in sorted(e.rglob('*')) if p.is_file() and p.name!='manifest.json'})
    count=len(manifest(e))
    print('=== GHO-CENTRIC COMPACT HANDOFF v1 ===')
    print('STATUS=STAGE4C_MUTATION_CHECKPOINT_PUSHED HEAD='+q['head']+' PARENT='+HEAD)
    print('BASELINE=402/402 NATIVE_REPLAYS=2x193 ACCEPTANCE=71_PER_BACKEND RETAINED_MUTATION_MANIFEST=60 REPRODUCED=47/47_BYTE_EXACT')
    print('GHOST=13/13 CONVENTIONAL=13/13 CONTROLS=2 SELECTED_EVIDENCE=57 PUBLIC_REPRODUCTION=PASS')
    print('PUBLIC_FILES='+str(n)+' PUBLIC_MANIFEST_SHA256='+q['public_manifest_sha256']+' RESEARCH_SCOPE='+SCOPE)
    print('MANIFEST_VERIFIED='+str(count)+' PRODUCTION_UNCHANGED=PASS GAME_UNCHANGED=PASS REMOTE_VERIFIED=PASS CLEAN_WORKTREE=PASS')
    print('WINNER=NONE INDEPENDENT_REVIEW_REQUEST=INCLUDED INDEPENDENT_REVIEW=PENDING PRODUCTION_PROMOTION=NOT_AUTHORIZED')
    print('NEXT=INDEPENDENT_REVIEW_AND_ARCHITECTURAL_DIFFERENTIATION EVIDENCE='+str(e))
    print('=== END HANDOFF ===')
if __name__=='__main__':
    mode=sys.argv[1];r=Path(os.environ['MUTATION']);e=Path(os.environ['E']);w=Path(os.environ['WORK'])
    if mode in ('before','after'):prior(r,e,w,mode)
    elif mode=='archive':archive(r,e,w)
    elif mode in ('staged','committed'):check_scope(e,w,mode)
    elif mode=='finish':finish(r,e,w)
    else:raise ValueError(mode)
