"""Fresh-process mutation test orchestration; no engine changes, no timing claims."""
import difflib,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
from catalog import plan,sha,EXPECTED

MODELS=('ghost','conventional')
def read(p):return json.loads(p.read_text())
def dump(p,obj):p.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
def files(root):
    return {str(p.relative_to(root)):sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
def process(root,model,dest):
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONHASHSEED='0')
    env.pop('PYTHONPATH',None);env.pop('PYTHONOPTIMIZE',None)
    result=subprocess.run([sys.executable,'-B','worker.py',model,str(dest)],cwd=root,env=env,capture_output=True,text=True,timeout=60)
    assert result.returncode==0,(model,result.returncode,result.stdout[-1000:],result.stderr[-2000:])
    assert not result.stdout and not result.stderr,(model,result.stdout,result.stderr)
    r=read(dest);assert r['model']==model and set(r['witnesses'])==set(EXPECTED)
    assert set(r['scenarios'])=={'expiry_boundary','local_withdrawal','faction_change','fact_revocation','combined_restore'}
    return r
def classification(row,result):
    w=result['witnesses'][row['witness']]
    assert w['expected']==row['expected']
    rejects=[n for n,v in result['scenarios'].items() if v['kind'] in ('oracle_rejection','valid_save_rejected')]
    errors=[n for n,v in result['scenarios'].items() if v['kind']=='unexpected_error']
    if row['id']=='C01':
        status='equivalent_control_pass' if w['kind']=='match' and not rejects and not errors and all(x['kind']=='match' for x in result['witnesses'].values()) else 'control_failure'
    elif w['kind']=='unexpected_error':status='inconclusive_witness_error'
    elif w['kind']=='match':status='unwitnessed_not_proven_equivalent'
    elif rejects:status='killed'
    elif errors:status='inconclusive_unexpected_error'
    else:status='survived'
    return dict(status=status,witness=w,oracle_rejections=rejects,unexpected_errors=errors,
                passed_scenarios=[n for n,v in result['scenarios'].items() if v['kind']=='pass'])
def main(src,work,e,expected_plan):
    pristine=files(src)
    rows=plan(src);dump(e/'mutation_plan.json',rows)
    assert sha(e/'mutation_plan.json')==expected_plan,'predeclared catalog mismatch'
    # Baseline must pass every direct witness and all frozen scenarios before faults.
    base=work/'control';shutil.copytree(src,base)
    for n in ('worker.py','witness.py','catalog.py'):shutil.copyfile(Path(__file__).parent/n,base/n)
    baseline={}
    for model in MODELS:
        result=process(base,model,e/f'baseline_{model}.json')
        assert all(x['kind']=='pass' for x in result['scenarios'].values()),result
        assert sum(x['steps'] for x in result['scenarios'].values())==71
        assert all(x['kind']=='match' for x in result['witnesses'].values()),result
        baseline[model]=dict(steps=71,witnesses=len(EXPECTED))
    base_files=files(base)
    results=[]
    for row in rows:
        ident=row['id'];mut=work/ident;shutil.copytree(base,mut)
        p=mut/row['file'];assert sha(p)==row['before_sha256']
        before=p.read_text();after=before.replace(row['anchor'],row['replacement'],1)
        assert before.count(row['anchor'])==1 and before!=after
        p.write_text(after);assert sha(p)==row['after_sha256']
        changed={n for n,h in files(mut).items() if base_files[n]!=h}
        assert changed=={row['file']}
        (e/(ident+'.diff')).write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='baseline/'+row['file'],tofile=ident+'/'+row['file'])))
        classified={}
        try:compile(after,row['file'],'exec')
        except SyntaxError as exc:
            assert ident=='C02',ident
            for m in MODELS:classified[m]=dict(status='invalid_control_rejected',line=exc.lineno)
        else:
            assert ident!='C02'
            for m in MODELS:
                result=process(mut,m,e/f'{ident}_{m}.json')
                classified[m]=classification(row,result)
        assert files(mut)=={**base_files,row['file']:row['after_sha256']}
        results.append(dict(id=ident,category=row['category'],kind=row['kind'],target=row['file'],before_sha256=row['before_sha256'],after_sha256=row['after_sha256'],models=classified))
        print(ident+' '+row['category']+' '+' '.join(m+'='+x['status'] for m,x in classified.items()),flush=True)
    assert files(src)==pristine and files(base)==base_files
    summary={}
    for model in MODELS:
        statuses=[x['models'][model]['status'] for x in results if x['kind']=='mutant']
        counts={k:statuses.count(k) for k in sorted(set(statuses))}
        qualified=counts.get('killed',0)+counts.get('survived',0)
        summary[model]=dict(counts=counts,attempted=len(statuses),qualified=qualified,kill_fraction=counts.get('killed',0)/qualified if qualified else None)
    assert all(x['models'][m]['status']==('equivalent_control_pass' if x['id']=='C01' else 'invalid_control_rejected') for x in results if x['kind']=='control' for m in MODELS)
    dump(e/'mutation_results.json',dict(plan_sha256=expected_plan,baseline=baseline,results=results,summary=summary,
         scope='shared host only, five frozen scenarios, same faults on both backends',
         limitations=['One source fault per variant (a localized semantic change may touch multiple lines). Not a random or exhaustive fault corpus.',
         'Independent direct contract witnesses qualify a mutation separately from detecting it in the existing frozen suite; witness-authored tests are not counted as frozen kills.',
         'All cases sharing a mutated host do not establish backend-specific defect sensitivity. Unexpected execution errors are not automatic kills.',
         'Equivalent classification limited to explicitly algebraically equivalent control under the typed clock contract. No equivalence is inferred from a surviving mutant.',
         'No change of fixtures, expected answers, production engine or game. No throughput, human effort or universal safety claim.'],winner=None))
    print('MUTATION_SUMMARY='+json.dumps(summary,sort_keys=True),flush=True)
if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
