"""Run one backend in a fresh process. Original acceptance runner is unchanged."""
import json,sys,traceback
from pathlib import Path
from accept_r5 import fixture,run,MODELS
from witness import witness
from catalog import EXPECTED
def exception(exc,scenario=None):
    frames=list(traceback.walk_tb(exc.__traceback__))
    last=frames[-1][0]
    step=None;phase=None
    for frame,line in frames:
        if Path(frame.f_code.co_filename).name=='accept_r5.py' and frame.f_code.co_name=='run' and scenario:
            st=frame.f_locals.get('st')
            if st is not None:step=next((i for i,x in enumerate(scenario['steps'],1) if x is st),None)
            phase=frame.f_code.co_name
    file=Path(last.f_code.co_filename).name
    # Only oracle/runner assertions or the known valid-save rejection count.
    oracle_files={'accept_r1.py','accept_r2.py','accept_r3.py','accept_r4.py','accept_r5.py'}
    if isinstance(exc,AssertionError) and file in oracle_files and step is not None:
        kind='oracle_rejection'
    elif isinstance(exc,ValueError) and str(exc)=='session snapshot roundtrip changed' and file=='host_stage4_r5.py' and step is not None:
        kind='valid_save_rejected'
    else:kind='unexpected_error'
    data=dict(kind=kind,exception=type(exc).__name__,file=file,line=frames[-1][1],function=last.f_code.co_name,step=step)
    if scenario and step is not None:
        st=scenario['steps'][step-1];data['operation']=st['op']
        data['expected_outcome']=st['expect']['outcome']
    if last.f_code.co_name=='check':
        loc=last.f_locals
        if 'got' in loc:data['actual_outcome']=loc['got']
        if 'actual' in loc and 'scenario' in loc:
            from accept_r1 import expected
            want=expected(loc['init'],loc['scenario'],loc['st'])
            data['different_projection_fields']=[k for k in want if loc['actual'].get(k)!=want[k]]
            data['snapshot_changed']=loc.get('before')!=loc.get('after')
    return data
def main(model,out):
    assert model in MODELS
    init,scenarios=fixture('stage4_fixtures.json')
    cases={}
    for s in scenarios:
        try:
            run(model,init,s)
            cases[s['id']]=dict(kind='pass',steps=len(s['steps']))
        except Exception as exc:cases[s['id']]=exception(exc,s)
    ws={}
    for name,expected in EXPECTED.items():
        try:
            actual=witness(model,name);ws[name]=dict(kind='match' if actual==expected else 'violation',actual=actual,expected=expected)
        except Exception as exc:ws[name]=dict(kind='unexpected_error',error=exception(exc),expected=expected)
    Path(out).write_text(json.dumps(dict(model=model,scenarios=cases,witnesses=ws),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main(*sys.argv[1:])
