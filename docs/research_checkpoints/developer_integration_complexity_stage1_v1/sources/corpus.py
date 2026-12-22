"""Predeclared bounded requirements and explicit expected record effects.

An instruction is (operation, positional arguments, keyword arguments, expected result).
Expected new record: (symbol, owner, immutable payload, speaker, parent, invalidations).
Expected retry: symbol; rejection: None. Save/restore checkpoints are explicit.
The oracle never calls either backend, derives no result from actual backend output,
and does not implement a general ledger.
"""
ROUTE = {'route': ('courier','sector','east')}
MULTI = {**ROUTE, 'appearance': ('courier','appearance','unknown')}
RESCUE = {'hazard': ('plant','hazard','unknown'), 'supply': ('depot','stock','unknown')}

def obs(actor, payload, result, **kw):
    return ('observe', (actor,payload), kw, result)

def rep(speaker, listener, source, payload, result, **kw):
    return ('report', (speaker,listener,source,payload), kw, result)

def row(symbol, owner, payload, speaker=None, parent=None, invalid=()):
    return (symbol,owner,payload,speaker,parent,invalid)

BASE = [
    obs('witness',{'direction':'west','coat':'blue'},row('a','witness',{'direction':'west','coat':'blue'})),
    rep('witness','guard','a',{'direction':'west'},row('b','guard',{'direction':'west'},'witness','a')),
    rep('guard','dispatch','b',None,row('c','dispatch',{'direction':'west'},'guard','b')),
    rep('guard','dispatch','b',None,'c'),
    rep('dispatch','witness','c',None,None), # cycle
    rep('guard','rival','a',None,None), # wrong owner
    rep('witness','rival','a',{'direction':'east'},None), # invented field value
    obs('scout',{'direction':'north'},row('d','scout',{'direction':'north'})),
    rep('scout','guard','d',None,row('e','guard',{'direction':'north'},'scout','d')),
    obs('witness',{'direction':'east'},row('f','witness',{'direction':'east'},invalid=(('a','direction'),)),replace='a'),
    rep('witness','guard','f',None,row('g','guard',{'direction':'east'},'witness','f',(('b','direction'),)),replace='b'),
    ('roundtrip',(),{},None),
    rep('witness','guard','f',None,'g',replace='b'),
    rep('guard','dispatch','g',None,row('h','dispatch',{'direction':'east'},'guard','g',(('c','direction'),)),replace='c'),
    obs('guard',{'direction':'south'},None,replace='a'), # foreign actor
    obs('guard',{'direction':'south'},None,replace='b'), # already corrected
    ('roundtrip',(),{},None),
]
# A second lineage, selective disclosure and a correction affecting two
# local records while retaining uncorrected fields in both.
MULTI_CHANGES = [
    obs('witness',{'coat':'blue','vehicle':'red'},row('i','witness',{'coat':'blue','vehicle':'red'}),fact='appearance'),
    rep('witness','guard','i',{'coat':'blue','vehicle':'red'},row('j','guard',{'coat':'blue','vehicle':'red'},'witness','i')),
    obs('scout',{'coat':'green','plate':'42'},row('k','scout',{'coat':'green','plate':'42'}),fact='appearance'),
    rep('scout','guard','k',None,row('l','guard',{'coat':'green','plate':'42'},'scout','k')),
    obs('guard',{'coat':'gray'},None,fact='appearance',fields={'g':['direction']}), # cross fact
    obs('guard',{'coat':'gray'},None,fact='appearance',fields={'i':['coat']}), # cross actor
    obs('guard',{'coat':'gray'},None,fact='appearance',fields={'j':['missing']}),
    obs('guard',{'coat':'gray'},row('m','guard',{'coat':'gray'},invalid=(('j','coat'),('l','coat'))),fact='appearance',fields={'j':['coat'],'l':['coat']}),
    rep('guard','dispatch','j',{'vehicle':'red'},row('n','dispatch',{'vehicle':'red'},'guard','j')),
    rep('guard','dispatch','m',None,row('o','dispatch',{'coat':'gray'},'guard','m')),
    ('roundtrip',(),{},None),
    rep('guard','dispatch','m',None,'o'),
    obs('guard',{'coat':'black'},None,fact='appearance',fields={'j':['coat']}),
    obs('guard',{'coat':'black'},None,fact='unregistered'),
    ('roundtrip',(),{},None),
]
# Independent game requirement: maintenance / rescue NPCs exchange hazard
# reports and supply state. No changes to either extended backend allowed.
TRANSFER = [
    obs('sensor',{'temperature':'high','access':'blocked'},row('a','sensor',{'temperature':'high','access':'blocked'}),fact='hazard'),
    obs('quartermaster',{'quantity':'2','condition':'ready'},row('b','quartermaster',{'quantity':'2','condition':'ready'}),fact='supply'),
    rep('sensor','technician','a',{'access':'blocked'},row('c','technician',{'access':'blocked'},'sensor','a')),
    rep('quartermaster','technician','b',None,row('d','technician',{'quantity':'2','condition':'ready'},'quartermaster','b')),
    rep('technician','coordinator','c',None,row('e','coordinator',{'access':'blocked'},'technician','c')),
    obs('sensor',{'access':'open','temperature':'normal'},row('f','sensor',{'access':'open','temperature':'normal'},invalid=(('a','access'),('a','temperature'))),fact='hazard',fields={'a':['access','temperature']}),
    rep('sensor','technician','f',{'access':'open'},row('g','technician',{'access':'open'},'sensor','f',(('c','access'),)),fields={'c':['access']}),
    rep('technician','coordinator','g',None,row('h','coordinator',{'access':'open'},'technician','g',(('e','access'),)),fields={'e':['access']}),
    obs('technician',{'condition':'bad'},None,fact='supply',fields={'g':['access']}),
    obs('technician',{'quantity':'1'},row('i','technician',{'quantity':'1'},invalid=(('d','quantity'),)),fact='supply',fields={'d':['quantity']}),
    ('roundtrip',(),{},None),
    rep('technician','coordinator','g',None,'h',fields={'e':['access']}),
    rep('technician','coordinator','i',None,row('j','coordinator',{'quantity':'1'},'technician','i')),
    rep('coordinator','sensor','h',None,None),
    ('roundtrip',(),{},None),
]
CASES = {
    'baseline_frozen': (0, ROUTE, BASE),
    'baseline_regression_extended': (1, ROUTE, BASE),
    'multi_fact_change': (1, MULTI, BASE + MULTI_CHANGES),
    'rescue_transfer': (1, RESCUE, TRANSFER),
}

# Host-side decisions at explicit checkpoints (1-based commands).
# A data consumer uses current fields only; no backend-specific decision logic.
BASE_DECISIONS = {
    1: [('guard','direction','wait')],
    3: [('dispatch','direction','search_west')],
    9: [('guard','direction','investigate')],
    11: [('guard','direction','investigate')],
    14: [('dispatch','direction','search_east')],
}
DECISIONS = {
    'baseline_frozen': BASE_DECISIONS,
    'baseline_regression_extended': BASE_DECISIONS,
    'multi_fact_change': {**BASE_DECISIONS,
        21: [('guard','coat','verify_identity')],
        25: [('guard','coat','identify_gray'),('guard','direction','investigate')],
        27: [('dispatch','coat','identify_gray'),('dispatch','direction','search_east')]},
    'rescue_transfer': {
        5: [('coordinator','access','hold')],
        8: [('coordinator','access','enter')],
        13: [('coordinator','access','enter'),('coordinator','quantity','allocate_1')],
    },
}
