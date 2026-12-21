from collections import UserDict
import unittest
from unittest.mock import patch
from research import release_candidate_v5 as m
from research.release_candidate_v5 import value_equal
from research.targeted_repair import value_equal as previous_equal


class ReleaseContractTests(unittest.TestCase):
    def test_typed_comparison(self):
        class L(list):
            pass
        class S(str):
            pass
        values = [None, True, False, 0, 1, 1.0, -0.0, 2**53+1, float(2**53+1),
                  'x', 'y', S('x'), {}, {'x':1}, {'x':True}, {'y':1},
                  [], [1], [True], [1,2], [1.0], L([1]), L([True]),
                  UserDict({'x':1}), UserDict({'x':True}), UserDict({'y':1}),
                  {'x':[True,{'y':1}]}, {'x':[1,{'y':1.0}]}, object()]
        for a in values:
            for b in values:
                self.assertEqual(value_equal(a,b), previous_equal(a,b), (a,b))

    def test_restore_and_legacy(self):
        w = m.KnowledgeWorld()
        w.fact('f',subject='s',predicate='p',value=1)
        rid = w.observe('a','f',details={'x':1})
        w.report('a','b',rid)
        s = w.snapshot()
        self.assertEqual(m.KnowledgeWorld.restore(s).snapshot(),s)
        for v in (1,2,3,4):
            prev=w.snapshot(); prev['snapshot_version']=v
            for r in prev['records'].values():
                if v<4: r.pop('equivalent_to'); r.pop('supersedes_fields')
                if v==1: r.pop('supersedes')
            self.assertEqual(m.KnowledgeWorld.restore(prev).snapshot(),s)
        for field,value,msg in [('snapshot_version',4.0,'representation'),
                                ('snapshot_version',5.0,'representation'),
                                ('obs_counter',True,'normalized structural'),
                                ('facts',[],'facts must be a mapping'),
                                ('snapshot_version',[],'malformed snapshot')]:
            bad=w.snapshot(); bad[field]=value
            with self.assertRaisesRegex(m.KnowledgeError,msg):
                m.KnowledgeWorld.restore(bad)
        # An unexpected exception on a structurally valid envelope is not
        # relabelled as bad input merely to pass the adversarial suite.
        with patch.object(m.KnowledgeWorld,'_restore_native',side_effect=KeyError('injected')):
            with self.assertRaisesRegex(KeyError,'injected'):
                m.KnowledgeWorld.restore(s)

    def test_graph_and_witness(self):
        w=m.KnowledgeWorld()
        w.fact('f',subject='s',predicate='p',value=1)
        a=w.observe('a','f',details={'x':1})
        b=w.report('a','b',a)
        c=w.report('b','c',b)
        w.observe('a','f',details={'x':2})
        bad=w.snapshot(); bad['actor_records']['a'].reverse()
        with self.assertRaisesRegex(m.KnowledgeError,'infeasible chronological'):
            m.KnowledgeWorld.restore(bad)
        # Real malformed equivalent delivery with no correction witness.
        a2=w.observe('d','f',details={'x':1})
        p=w.report('d','b',a2)
        s=w.snapshot(); s['records'][p]['equivalent_to']=b
        with self.assertRaisesRegex(m.KnowledgeError,'no field correction witness'):
            m.KnowledgeWorld.restore(s)
        self.assertEqual(w.snapshot()['records'][c]['source_record'],b)

    def test_legacy_version_assertions_replaced(self):
        w=m.KnowledgeWorld()
        empty=w.snapshot(); empty['snapshot_version']=1
        self.assertEqual(m.KnowledgeWorld.restore(empty).snapshot(),w.snapshot())
        w.fact('f1',subject='car_17',predicate='stolen_by',value='player')
        src=w.observe('a','f1',details={'shirt_color':'blue','direction':'west'})
        old=w.report('a','police',src)
        w.observe('police','f1',details={'shirt_color':'gray'},supersedes_fields={old:['shirt_color']})
        restored=m.KnowledgeWorld.restore(w.snapshot())
        self.assertEqual(restored.snapshot(),w.snapshot())
        self.assertEqual(restored.view('police',current_only=True).items,w.view('police',current_only=True).items)
        legacy=w.snapshot(); legacy['snapshot_version']=2
        for rec in legacy['records'].values(): rec.pop('supersedes_fields')
        migrated=m.KnowledgeWorld.restore(legacy).snapshot()
        self.assertEqual(migrated['snapshot_version'],5)
        self.assertTrue(all(rec['supersedes_fields']=={} for rec in migrated['records'].values()))
        w=m.KnowledgeWorld()
        w.fact('f1',subject='car_17',predicate='stolen_by',value='player')
        obs=w.observe('a','f1',details={'shirt':'blue'})
        w.report('a','b',obs)
        legacy=w.snapshot(); legacy['snapshot_version']=1
        for rec in legacy['records'].values(): rec.pop('supersedes')
        migrated=m.KnowledgeWorld.restore(legacy).snapshot()
        self.assertEqual(migrated['snapshot_version'],5)
        self.assertTrue(all(rec['supersedes']==[] for rec in migrated['records'].values()))

    def test_delivery_identity_and_duplicate(self):
        from copy import deepcopy
        for plain_first in (True,False):
            w=m.KnowledgeWorld()
            w.fact('f',subject='s',predicate='p',value=1)
            a=w.observe('a','f',details={'x':1,'y':2})
            c=w.observe('c','f',details={'x':1.0,'y':2})
            old=w.observe('b','f',details={'x':0,'y':0})
            target=w.report('a','b',a,supersedes_fields={old:['x','y']})
            if plain_first: plain=w.report('c','b',c)
            rid=w.report('c','b',c,supersedes_fields={old:['x']})
            if not plain_first: plain=w.report('c','b',c)
            self.assertNotEqual(plain,rid)
            s=w.snapshot()
            self.assertEqual(s['records'][rid]['equivalent_to'],target)
            for fields in (['x'],['y'],['y','x']):
                self.assertEqual(w.report('c','b',c,supersedes_fields={old:fields}),rid)
            self.assertEqual(w.snapshot(),s)
            fresh=m.KnowledgeWorld.restore(s)
            self.assertEqual(fresh.report('c','b',c),plain)
            self.assertEqual(fresh.report('c','b',c,supersedes_fields={old:['y']}),rid)
            self.assertEqual(fresh.snapshot(),s)
            bad=deepcopy(s)
            bad['report_counter']+=1
            duplicate='rep_%06d'%bad['report_counter']
            bad['records'][duplicate]=deepcopy(s['records'][rid])
            bad['actor_records']['b'].append(duplicate)
            for v in (4,5):
                bad['snapshot_version']=v
                with self.assertRaisesRegex(m.KnowledgeError,'duplicate equivalent delivery class'):
                    m.KnowledgeWorld.restore(bad)

    def test_validator_helpers_and_boundary(self):
        from copy import deepcopy
        w=m.KnowledgeWorld()
        s=w.snapshot()
        self.assertEqual(m.shape_issues(s,5),())
        self.assertEqual(m.shape_issues([],5),('envelope',))
        self.assertEqual(m.shape_issues(dict(s,facts=[]),5),('facts',))
        self.assertFalse(m.feasible({'a'}, {('a','b')}))
        self.assertFalse(m.feasible({'a'}, {('b','a')}))
        self.assertFalse(m.feasible({'a'}, {('a','a')}))
        self.assertTrue(m.feasible({'a','b'}, {('a','b')}))
        w.fact('f',subject='s',predicate='p',value=1)
        rid=w.observe('a','f',details={'x':1})
        s=w.snapshot()
        for field,v in [('kind','bad'),('actor',''),('fact_ref',''),('details',[]),('details',{}),
                        ('supersedes',None),('supersedes_fields',[]),('supersedes_fields',{'': ['x']}),
                        ('supersedes_fields',{rid:[]}),('supersedes_fields',{rid:['']}),
                        ('equivalent_to',True),('source_actor','a'),('source_record',rid)]:
            r=deepcopy(s['records'][rid]); r[field]=v
            self.assertFalse(m.record_shape(r))
        self.assertFalse(m.record_shape([]))
        self.assertFalse(m.record_shape({}))
        for f,v in [('subject',''),('predicate',''),('metadata',[])]:
            bad=deepcopy(s);bad['facts']['f'][f]=v
            self.assertIn('fact:f',m.shape_issues(bad,5))
        for k,badval,label in [('facts',{'f':[]},'fact:f'),('facts',{1:s['facts']['f']},'fact:1'),
                               ('facts',{'f':{}},'fact:f'),('records',{1:s['records'][rid]},'record:1'),
                               ('actor_records',{1:[rid]},'index:1'),('actor_records',{'a':None},'index:a')]:
            bad=dict(s,**{k:badval})
            self.assertIn(label,m.shape_issues(bad,5))
        # Test witness helper precondition separately; real core rejects these edges earlier.
        bad={'records':{'x':dict(equivalent_to='y',supersedes=['z'],supersedes_fields={})}}
        with self.assertRaisesRegex(m.KnowledgeError,'cannot introduce'):
            m.require_equivalent_witness(bad,m.KnowledgeError)
        from ghost_knowledge import KnowledgeWorld, KnowledgeError
        with self.assertRaisesRegex(KnowledgeError,'unsupported snapshot version'):
            KnowledgeWorld.restore(s)
