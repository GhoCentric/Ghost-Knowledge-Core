"""Independent direct host-contract witnesses, not generated from frozen traces."""
from accept_r5 import fresh,facts_for,MODELS
from host_stage3 import Denied
from host_stage4_r5 import PersistentSession

INIT={'members':{'A':'red','B':'red','C':'red','D':'amber','U':'neutral'},
      'facts':['route','badge'],'bridges':[['C','D']]}
def rows(h,actor,fact='route'):
    return [r['details'] for r in h.effective(actor,fact)]
def deny(fn):
    try:fn()
    except Denied:return True
    return False
def unchanged(h,fn):
    before=h.snapshot();blocked=deny(fn)
    return {'denied':blocked,'unchanged':before==h.snapshot()}
def witness(model,name):
    h=fresh(model,INIT)
    if name=='unauthorized':
        a=h.observe('A','route',{'coat':'blue'},None)
        return unchanged(h,lambda:h.report('A','D','route',a,['coat']))
    if name=='boundary':
        h.observe('A','route',{'coat':'blue'},3);h.advance(3)
        return dict(effective=rows(h,'A'),history=len(h.history('A','route')))
    if name=='relay':
        a=h.observe('A','route',{'coat':'blue'},3);h.advance(2)
        h.report('A','B','route',a,['coat']);h.advance(3)
        return dict(deadline=h.history('B','route')[0]['deadline'],effective=rows(h,'B'))
    if name=='foreign':
        a=h.observe('A','route',{'coat':'blue'},None)
        return unchanged(h,lambda:h.withdraw('B','route',a,['coat']))
    if name=='downstream':
        a=h.observe('A','route',{'coat':'blue','direction':'west'},None)
        h.report('A','B','route',a,['coat','direction']);h.withdraw('A','route',a,['direction'])
        return dict(local=rows(h,'A'),downstream=rows(h,'B'))
    if name=='expired_delivery':
        a=h.observe('A','route',{'coat':'blue'},3);h.advance(4)
        return unchanged(h,lambda:h.report('A','B','route',a,['coat']))
    if name=='faction':
        h.observe('B','route',{'coat':'blue'},None);h.faction('B','amber')
        return dict(effective=rows(h,'B'),history=len(h.history('B','route')),withdrawals=len(h.withdrawals),member=h.policy.factions['B'])
    if name=='reverse':
        a=h.observe('A','route',{'coat':'blue'},None);b=h.observe('B','route',{'coat':'gray'},None)
        h.block('A','B','route',True)
        return dict(forward_denied=deny(lambda:h.report('A','B','route',a,['coat'])),reverse_denied=deny(lambda:h.report('B','A','route',b,['coat'])))
    if name=='other_fact':
        a=h.observe('A','badge',{'color':'gold'},None);h.block('A','B','route',True)
        return dict(other_denied=deny(lambda:h.report('A','B','badge',a,['color'])))
    if name=='retry':
        a=h.observe('A','route',{'coat':'blue'},None);h.report('A','B','route',a,['coat'])
        h.block('A','B','route',True)
        return unchanged(h,lambda:h.report('A','B','route',a,['coat']))
    if name.startswith('restore_'):
        a=h.observe('A','route',{'coat':'blue','direction':'west'},5)
        if name=='restore_tick':h.advance(2)
        elif name=='restore_withdrawals':h.withdraw('A','route',a,['coat'])
        elif name=='restore_blocks':h.block('A','B','route',True)
        else:raise AssertionError(name)
        raw=h.snapshot()
        try:new=PersistentSession.from_snapshot(MODELS[model],facts_for(INIT),raw)
        except ValueError as exc:
            # This precise existing roundtrip rejection is a contract failure
            # on a valid self-produced save, not an arbitrary crash.
            if str(exc)!='session snapshot roundtrip changed':raise
            return dict(restored=False,error='session snapshot roundtrip changed')
        value={'restore_tick':('tick',new.tick),'restore_withdrawals':('withdrawals',len(new.withdrawals)),
               'restore_blocks':('blocks',len(new.policy.denied_facts))}[name]
        return dict(restored=True,same=new.snapshot()==raw,**{value[0]:value[1]})
    raise AssertionError(name)
