"""Predeclared, source-anchored faults derived from frozen Stage 4A protocol.
All mutations act in shared host source, never engine, comparator or oracle.
"""
from pathlib import Path
import hashlib,json
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# id, category, file, exact old/new anchor, direct witness name.
# Each witness is independently specified in witness.py before executing candidate.
MUTANTS=[
 ('M01','unauthorized_report','host_stage3.py',
  'return self.permits(speaker, listener) and (speaker, listener, fact) not in self.denied_facts',
  'return (speaker, listener, fact) not in self.denied_facts','unauthorized'),
 ('M02','expiry_boundary','host_stage4_r1.py','return deadline is None or self.tick < deadline',
  'return deadline is None or self.tick <= deadline','boundary'),
 ('M03','relay_deadline_reset','host_stage4_r1.py','self.records[rid] = (listener, fact, deadline)',
  'self.records[rid] = (listener, fact, None if deadline is None else deadline + 1)','relay'),
 ('M04','foreign_withdrawal','host_stage4_r2.py','owner, lineage, _ = self.records[source]\n        if owner != actor',
  'owner, lineage, _ = self.records[source]\n        actor = owner\n        if owner != actor','foreign'),
 ('M05','downstream_mutation','host_stage4_r2.py',
  "return {key for event in self.withdrawals if event['source'] == source\n                for key in event['keys']}",
  "parents = set()\n        if source in self.records:\n            owner, fact, _ = self.records[source]\n            parents = {r['source_record'] for r in self.backend.scoped_history(owner, fact) if r['id'] == source}\n        return {key for event in self.withdrawals if event['source'] == source or event['source'] in parents\n                for key in event['keys']}",'downstream'),
 ('M06','lifetime_leakage','host_stage4_r1.py','if owner != speaker or lineage != fact or not self._active(source):',
  'if owner != speaker or lineage != fact:','expired_delivery'),
 ('M07','faction_wipe','host_stage4_r3.py','self.policy.factions[actor] = faction',
  "self.policy.factions[actor] = faction\n        for rid, (owner, fact, _) in list(self.records.items()):\n            if owner == actor:\n                for row in self.effective(actor, fact):\n                    if row['id'] == rid:\n                        self.withdraw(actor, fact, rid, list(row['details']))",'faction'),
 ('M08','reverse_block','host_stage3.py','and (speaker, listener, fact) not in self.denied_facts',
  'and (listener, speaker, fact) not in self.denied_facts','reverse'),
 ('M09','fact_block_scope','host_stage3.py','and (speaker, listener, fact) not in self.denied_facts',
  'and not any(edge[:2] == (speaker, listener) for edge in self.denied_facts)','other_fact'),
 ('M10','retry_bypass','host_stage3.py','    if not policy.permits_fact(speaker, listener, fact):',
  "    for row in backend.scoped_history(listener, fact):\n        if row['source_actor'] == speaker and row['source_record'] == source and set(row['details']) == set(keys):\n            return row['id']\n    if not policy.permits_fact(speaker, listener, fact):",'retry'),
 ('M11','incomplete_restore','host_stage4_r5.py',"restored.tick = state['tick']",'restored.tick = 0','restore_tick'),
 ('M12','incomplete_restore','host_stage4_r5.py',"restored.withdrawals = state['withdrawals']",'restored.withdrawals = []','restore_withdrawals'),
 ('M13','incomplete_restore','host_stage4_r5.py',"restored.policy.denied_facts = set(map(tuple, state['blocks']))",'restored.policy.denied_facts = set()','restore_blocks'),
]
CONTROL=('C01','equivalent_control','host_stage4_r1.py','return deadline is None or self.tick < deadline','return deadline is None or deadline > self.tick','boundary')
# Invalid syntax is an explicit harness control, not a scored defect.
INVALID=('C02','invalid_control','host_stage4_r1.py','return deadline is None or self.tick < deadline','return (','boundary')
EXPECTED={
 'unauthorized':{'denied':True,'unchanged':True},
 'boundary':{'effective':[],'history':1},
 'relay':{'deadline':3,'effective':[]},
 'foreign':{'denied':True,'unchanged':True},
 'downstream':{'local':[{'coat':'blue'}],'downstream':[{'coat':'blue','direction':'west'}]},
 'expired_delivery':{'denied':True,'unchanged':True},
 'faction':{'effective':[{'coat':'blue'}],'history':1,'withdrawals':0,'member':'amber'},
 'reverse':{'forward_denied':True,'reverse_denied':False},
 'other_fact':{'other_denied':False},
 'retry':{'denied':True,'unchanged':True},
 'restore_tick':{'restored':True,'tick':2,'same':True},
 'restore_withdrawals':{'restored':True,'withdrawals':1,'same':True},
 'restore_blocks':{'restored':True,'blocks':1,'same':True},
}
def plan(root):
    rows=[]
    for ident,category,name,old,new,witness in [*MUTANTS,CONTROL,INVALID]:
        p=root/name;data=p.read_text()
        assert data.count(old)==1,(ident,name)
        after=data.replace(old,new,1)
        rows.append(dict(id=ident,category=category,file=name,anchor=old,replacement=new,before_sha256=sha(p),after_sha256=hashlib.sha256(after.encode()).hexdigest(),witness=witness,expected=EXPECTED[witness],kind='mutant' if ident.startswith('M') else 'control'))
    return rows
