"""Predeclared expected effects. No oracle derives effects from backend state."""
from corpus import row, obs, rep

FACTS={'route': ('courier','sector','east')}
FACTIONS={'witness':'red','guard':'red','dispatch':'red','scout':'amber','rival':'amber','mediator':'neutral'}
BRIDGES={('dispatch','rival')}
# command register: (fact, subject, predicate, truth), expected bool
# command policy: (speaker, listener, enabled), expected None
# command report marked blocked: explicit expected policy denial, not ledger rejection
# command scope: actor, fact, expected record labels in order
def register(fact, subject, predicate, truth, expected=True):
    return ('register',(fact, subject, predicate, truth),{},expected)
def bridge(speaker,listener,enabled):
    return ('policy',(speaker,listener,enabled),{},None)
def blocked(speaker,listener,source):
    return ('blocked',(speaker,listener,source),{},None)
def scope(actor,fact,*labels):
    return ('scope',(actor,fact),{},labels)
SAVE=('roundtrip',(),{},None)

# Same key and conflicting values in independent facts need strict fact isolation.
DYNAMIC=[
    obs('witness',{'direction':'west','coat':'blue'},row('a','witness',{'direction':'west','coat':'blue'})),
    register('evac','evacuee','sector','north'),
    register('evac','evacuee','sector','south',False),
    scope('witness','evac'),
    obs('witness',{'direction':'north'},row('b','witness',{'direction':'north'}),fact='evac'),
    rep('witness','guard','a',None,row('c','guard',{'direction':'west','coat':'blue'},'witness','a')),
    rep('witness','guard','b',None,row('d','guard',{'direction':'north'},'witness','b')),
    scope('guard','route','c'),scope('guard','evac','d'),
    obs('guard',{'direction':'south'},None,fact='evac',fields={'c':['direction']}),
    obs('guard',{'direction':'east'},row('e','guard',{'direction':'east'},invalid=(('c','direction'),)),fields={'c':['direction']}),
    scope('guard','route','c','e'),scope('guard','evac','d'),
    SAVE,
    rep('guard','dispatch','e',None,row('f','dispatch',{'direction':'east'},'guard','e')),
    rep('guard','dispatch','d',None,row('g','dispatch',{'direction':'north'},'guard','d')),
    scope('dispatch','route','f'),scope('dispatch','evac','g'),
    scope('uninformed','route'),scope('guard','unknown'),
    SAVE,
]
# Directed bridge opens/closes; denial must never reach a backend, nor erase received history.
COMM=[
    obs('witness',{'direction':'west'},row('a','witness',{'direction':'west'})),
    rep('witness','guard','a',None,row('b','guard',{'direction':'west'},'witness','a')),
    rep('guard','dispatch','b',None,row('c','dispatch',{'direction':'west'},'guard','b')),
    blocked('guard','rival','b'),
    rep('dispatch','rival','c',None,row('d','rival',{'direction':'west'},'dispatch','c')),
    bridge('dispatch','rival',False),
    obs('witness',{'direction':'east'},row('e','witness',{'direction':'east'},invalid=(('a','direction'),)),fields={'a':['direction']}),
    rep('witness','guard','e',None,row('f','guard',{'direction':'east'},'witness','e',(('b','direction'),)),fields={'b':['direction']}),
    rep('guard','dispatch','f',None,row('g','dispatch',{'direction':'east'},'guard','f',(('c','direction'),)),fields={'c':['direction']}),
    blocked('dispatch','rival','g'),scope('rival','route','d'),SAVE,
    bridge('dispatch','rival',True),
    rep('dispatch','rival','g',None,row('h','rival',{'direction':'east'},'dispatch','g',(('d','direction'),)),fields={'d':['direction']}),
    rep('dispatch','rival','g',None,'h',fields={'d':['direction']}),
    blocked('rival','dispatch','h'),
    scope('rival','route','h'),
    bridge('rival','mediator',True),
    rep('rival','mediator','h',None,row('i','mediator',{'direction':'east'},'rival','h')),
    bridge('mediator','witness',True),
    rep('mediator','witness','i',None,None),
    scope('witness','route','e'),scope('mediator','route','i'),SAVE,
]
CASES={'dynamic_fact_isolation':DYNAMIC,'faction_rule_change':COMM}
