"""Conventional game-side actor ledger for the scenario's explicit domain.

Indexed per-actor record lists, immutable historical payloads, field invalidation,
exact retry map, JSON persistence. Not a general-purpose untrusted save validator.
"""
from copy import deepcopy
import json

class RuleError(ValueError):
    pass

class Conventional:
    error = RuleError

    def __init__(self):
        self.rows = {}
        self.owners = {}
        self.retry = {}

    def _append(self, actor, details, speaker, source, replace):
        if not details or any(type(v) is not str for v in details.values()):
            raise RuleError('scenario requires nonempty string fields')
        if replace is not None:
            target = self.rows.get(replace)
            if (target is None or target['actor'] != actor or
                    'direction' not in target['details'] or 'direction' in target['invalid']):
                raise RuleError('invalid local direction correction')
        rid = str(len(self.rows)+1)
        row = dict(actor=actor, details=deepcopy(details), source_actor=speaker,
                   source_record=source, invalid=[], replaces=replace)
        self.rows[rid] = row
        self.owners.setdefault(actor,[]).append(rid)
        if replace is not None:
            self.rows[replace]['invalid'].append('direction')
        return rid

    def observe(self, actor, details, replace=None):
        return self._append(actor,details,None,None,replace)

    def report(self,speaker,listener,source,details=None,replace=None):
        row = self.rows.get(source)
        if row is None or row['actor'] != speaker:
            raise RuleError('speaker does not possess source')
        ancestor=source
        while ancestor is not None:
            item=self.rows[ancestor]
            if item['actor']==listener:
                raise RuleError('provenance cycle')
            ancestor=item['source_record']
        payload = row['details'] if details is None else details
        if any(k not in row['details'] or row['details'][k] != v for k,v in payload.items()):
            raise RuleError('source does not contain report')
        key = json.dumps([speaker,listener,source,payload,replace],sort_keys=True)
        if key in self.retry:
            return self.retry[key]
        rid = self._append(listener,payload,speaker,source,replace)
        self.retry[key] = rid
        return rid

    def history(self,actor):
        items=[]
        for rid in self.owners.get(actor,[]):
            row=self.rows[rid]
            current={k:v for k,v in row['details'].items() if k not in row['invalid']}
            items.append(dict(id=rid,details=deepcopy(row['details']),current_details=current,
                              source_actor=row['source_actor'],source_record=row['source_record']))
        return items

    def view(self,actor):
        result=[]
        for rid in self.owners.get(actor,[]):
            row=self.rows[rid]
            current={k:v for k,v in row['details'].items() if k not in row['invalid']}
            if current:
                result.append(dict(id=rid,details=current))
        return result

    def dump(self):
        return json.dumps(dict(version=1,rows=self.rows),sort_keys=True,separators=(',',':')).encode()

    def restore(self,raw):
        state=json.loads(raw)
        if state['version'] != 1:
            raise RuleError('wrong conventional save version')
        # Trusted, self-produced snapshot; reconstruct indexes via ordinary operations.
        rebuilt=Conventional()
        for rid in sorted(state['rows'],key=int):
            row=state['rows'][rid]
            if row['source_record'] is None:
                actual=rebuilt.observe(row['actor'],row['details'],row['replaces'])
            else:
                actual=rebuilt.report(row['source_actor'],row['actor'],row['source_record'],
                                      row['details'],row['replaces'])
            if actual != rid:
                raise RuleError('record identity changed')
        if rebuilt.dump() != raw:
            raise RuleError('roundtrip changed')
        self.rows,self.owners,self.retry=rebuilt.rows,rebuilt.owners,rebuilt.retry
