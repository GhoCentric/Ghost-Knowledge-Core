from collections import UserDict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from research.compatibility_reconciliation import candidate_module, value_equal
from research.targeted_repair import value_equal as previous_equal


class ReconciliationTests(unittest.TestCase):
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
        with TemporaryDirectory() as d:
            m = candidate_module(Path('ghost_knowledge/core.py').read_text(),Path(d)/'candidate.py')
            w = m.KnowledgeWorld()
            w.fact('f',subject='s',predicate='p',value=1)
            rid = w.observe('a','f',details={'x':1})
            w.report('a','b',rid)
            s = w.snapshot()
            self.assertEqual(m.KnowledgeWorld.restore(s).snapshot(),s)
            for v in (1,2,3):
                prev=w.snapshot(); prev['snapshot_version']=v
                for r in prev['records'].values():
                    r.pop('equivalent_to'); r.pop('supersedes_fields')
                    if v==1: r.pop('supersedes')
                self.assertEqual(m.KnowledgeWorld.restore(prev).snapshot(),s)
            for field,value,msg in [('snapshot_version',4.0,'representation'),
                                    ('obs_counter',True,'normalized structural'),
                                    ('facts',[],'facts must be a mapping'),
                                    ('snapshot_version',[],'malformed snapshot')]:
                bad=w.snapshot(); bad[field]=value
                with self.assertRaisesRegex(m.KnowledgeError,msg):
                    m.KnowledgeWorld.restore(bad)
            # An unexpected exception on a structurally valid envelope is not
            # relabelled as bad input merely to pass the adversarial suite.
            parent=m.KnowledgeWorld.__mro__[1]
            with patch.object(parent,'restore',side_effect=KeyError('injected')):
                with self.assertRaisesRegex(KeyError,'injected'):
                    m.KnowledgeWorld.restore(s)

    def test_graph_and_witness(self):
        with TemporaryDirectory() as d:
            m=candidate_module(Path('ghost_knowledge/core.py').read_text(),Path(d)/'candidate.py')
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
