"""Conventional game-side actor ledger for the expanded scenarios' explicit domain.

Indexed per-actor record lists, immutable historical payloads, field invalidation,
exact retry map, JSON persistence. Not a general-purpose untrusted save validator.
"""
from copy import deepcopy
import json

class RuleError(ValueError):
    pass

class Conventional:
    error = RuleError

    def __init__(self, facts):
        self.facts = deepcopy(facts)
        self.rows = {}
        self.owners = {}
        self.retry = {}

    def _append(self, actor, fact, details, speaker, source, corrections):
        if fact not in self.facts:
            raise RuleError('unknown fact')
        if not details or any(type(v) is not str for v in details.values()):
            raise RuleError('scenario requires nonempty string fields')
        for target_id, fields in corrections.items():
            target = self.rows.get(target_id)
            if (target is None or target['actor'] != actor or target['fact'] != fact
                    or not fields or len(set(fields)) != len(fields)
                    or any(k not in target['details'] or k in target['invalid'] for k in fields)):
                raise RuleError('invalid local field correction')
        rid = str(len(self.rows)+1)
        row = dict(actor=actor, fact=fact, details=deepcopy(details), source_actor=speaker,
                   source_record=source, invalid=[], corrections=deepcopy(corrections))
        self.rows[rid] = row
        self.owners.setdefault(actor,[]).append(rid)
        for target_id, fields in corrections.items():
            self.rows[target_id]['invalid'].extend(fields)
        return rid

    @staticmethod
    def _corrections(replace, fields):
        return ({k:sorted(v) for k,v in fields.items()} if fields is not None
                else {replace:['direction']} if replace else {})

    def observe(self, actor, details, replace=None, *, fact='route', fields=None):
        return self._append(actor,fact,details,None,None,self._corrections(replace,fields))

    def report(self,speaker,listener,source,details=None,replace=None,*,fields=None):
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
        corrections=self._corrections(replace,fields)
        key = json.dumps([speaker,listener,source,payload,corrections],sort_keys=True)
        if key in self.retry:
            return self.retry[key]
        rid = self._append(listener,row['fact'],payload,speaker,source,corrections)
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
        return json.dumps(dict(version=2,facts=self.facts,rows=self.rows),sort_keys=True,separators=(',',':')).encode()

    def restore(self,raw):
        state=json.loads(raw)
        if state['version'] != 2:
            raise RuleError('wrong conventional save version')
        # Trusted, self-produced snapshot; reconstruct indexes via ordinary operations.
        rebuilt=Conventional(state['facts'])
        for rid in sorted(state['rows'],key=int):
            row=state['rows'][rid]
            if row['source_record'] is None:
                actual=rebuilt.observe(row['actor'],row['details'],fact=row['fact'],fields=row['corrections'])
            else:
                actual=rebuilt.report(row['source_actor'],row['actor'],row['source_record'],
                                      row['details'],fields=row['corrections'])
            if actual != rid:
                raise RuleError('record identity changed')
        if rebuilt.dump() != raw:
            raise RuleError('roundtrip changed')
        self.facts,self.rows,self.owners,self.retry=rebuilt.facts,rebuilt.rows,rebuilt.owners,rebuilt.retry
