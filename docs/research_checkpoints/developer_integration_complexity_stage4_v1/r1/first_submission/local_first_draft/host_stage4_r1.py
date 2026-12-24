"""R1 only: host-owned deadline overlay over the existing Stage 3 adapters."""
import base64
import json
from host_stage3 import Policy, Denied, report_current

class ExpirySession:
    def __init__(self, backend, facts, members, bridges):
        self.backend = backend(facts)
        self.facts = dict(facts)
        self.policy = Policy(members, bridges)
        self.tick = 0
        self.records = {}

    def _identity(self, actor, fact):
        if type(actor) is not str or actor not in self.policy.factions:
            raise Denied('unknown actor')
        if type(fact) is not str or fact not in self.facts:
            raise Denied('unknown fact')

    def advance(self, tick):
        if type(tick) is not int or tick < self.tick:
            raise Denied('invalid clock')
        self.tick = tick

    def observe(self, actor, fact, details, deadline):
        self._identity(actor, fact)
        if type(details) is not dict or not details or any(type(k) is not str or not k or type(v) is not str for k,v in details.items()):
            raise Denied('invalid details')
        if deadline is not None and (type(deadline) is not int or deadline <= self.tick):
            raise Denied('invalid deadline')
        try:
            rid = self.backend.observe(actor, details, fact=fact)
        except self.backend.error as exc:
            raise Denied(str(exc)) from exc
        self.records[rid] = (actor, fact, deadline)
        return rid

    def _active(self, rid):
        deadline = self.records[rid][2]
        return deadline is None or self.tick < deadline

    def report(self, speaker, listener, fact, source, keys):
        self._identity(speaker, fact)
        self._identity(listener, fact)
        if type(source) is not str or source not in self.records:
            raise Denied('unknown source')
        owner, lineage, deadline = self.records[source]
        if owner != speaker or lineage != fact or not self._active(source):
            raise Denied('source not effective')
        if type(keys) is not list or not keys or any(type(k) is not str or not k for k in keys) or len(set(keys)) != len(keys):
            raise Denied('invalid field list')
        try:
            rid = report_current(self.backend, self.policy, speaker, listener, fact, source, keys)
        except self.backend.error as exc:
            raise Denied(str(exc)) from exc
        if rid not in self.records:
            self.records[rid] = (listener, fact, deadline)
        return rid

    def history(self, actor, fact):
        if actor not in self.policy.factions or fact not in self.facts:
            return []
        return [dict(id=r['id'], owner=actor, fact=fact, details=r['details'],
                     source_actor=r['source_actor'], source_record=r['source_record'],
                     deadline=self.records[r['id']][2])
                for r in self.backend.scoped_history(actor, fact)]

    def effective(self, actor, fact):
        if actor not in self.policy.factions or fact not in self.facts:
            return []
        return [dict(id=r['id'], details=r['details'])
                for r in self.backend.scoped_view(actor, fact) if self._active(r['id'])]

    def snapshot(self):
        return json.dumps(dict(schema=1, backend=base64.b64encode(self.backend.dump()).decode('ascii'),
                               tick=self.tick, records=list(self.records.items()),
                               factions=self.policy.factions, bridges=sorted(self.policy.bridges),
                               blocks=sorted(self.policy.denied_facts)),
                          sort_keys=True,separators=(',',':')).encode()
