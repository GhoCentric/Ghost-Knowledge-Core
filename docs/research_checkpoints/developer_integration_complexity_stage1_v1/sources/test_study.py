import copy
import json
import unittest
from unittest.mock import patch
import run_study as r
from corpus import CASES, MULTI
from conventional_extended import Conventional, RuleError
from ghost_extended import Ghost
from ghost_knowledge_preview import KnowledgeError
from host_policy import decide

class StudyTests(unittest.TestCase):
    def test_frozen_and_extended(self):
        outcomes={}
        for case in CASES:
            a,b=(r.run(case,backend) for backend in ('ghost','conventional'))
            for k in ('trace','counts','final_records'):
                self.assertEqual(a[k],b[k])
            outcomes[case]=a['trace']
        self.assertEqual(outcomes['baseline_frozen'],outcomes['baseline_regression_extended'])

    def test_oracle_detects_semantic_fault(self):
        old=Conventional.history
        def faulty(self, actor):
            items=old(self,actor)
            if items:
                items[0]['details']['direction']='invented'
            return items
        with patch.object(Conventional,'history',faulty):
            with self.assertRaisesRegex(AssertionError,'history'):
                r.run('multi_fact_change','conventional')

    def test_oracle_detects_noop_restore(self):
        with patch.object(Conventional,'restore',lambda self,raw:None):
            with self.assertRaisesRegex(AssertionError,'nonexact restore'):
                r.run('multi_fact_change','conventional')

    def test_oracle_detects_expected_decision_fault(self):
        with patch.object(r,'decide',return_value='wrong'):
            with self.assertRaisesRegex(AssertionError,'host decision'):
                r.run('multi_fact_change','ghost')

    def test_boundary_support(self):
        for cls,error in ((Conventional,RuleError),(Ghost,KnowledgeError)):
            x=cls(MULTI)
            a=x.observe('a',{'direction':'west','coat':'blue'})
            for kwargs in ({'fields':{'missing':['direction']}},{'fields':{a:[]}},
                           {'fields':{a:['direction','direction']}},{'fact':'missing'}):
                old=x.dump()
                with self.assertRaises(error):
                    x.observe('a',{'direction':'east'},**kwargs)
                self.assertEqual(old,x.dump())
            for args in (('a','b','missing',None),('a','b',a,{})):
                old=x.dump()
                with self.assertRaises(error):
                    x.report(*args)
                self.assertEqual(old,x.dump())
            report=x.report('a','b',a,None)
            self.assertEqual(report,x.report('a','b',a,{'direction':'west','coat':'blue'}))
            with self.assertRaises(error):
                x.observe('a',{})
            # Detached results: caller cannot change owned historical/current values.
            h=x.history('a');h[0]['details']['direction']='false'
            v=x.view('a');v[0]['details']['direction']='false'
            self.assertEqual(x.history('a')[0]['details']['direction'],'west')
            self.assertEqual(x.view('a')[0]['details']['direction'],'west')
            # Correct both fields with distinct report from same fact.
            a2=x.observe('a',{'direction':'north','coat':'gray'})
            r2=x.report('a','b',a2,None,fields={report:['direction','coat']})
            self.assertEqual(r2,x.report('a','b',a2,None,fields={report:['coat','direction']}))
            self.assertEqual(len(x.view('b')),1)

    def test_conventional_trusted_restore_guards(self):
        x=Conventional(MULTI)
        x.observe('a',{'direction':'west'})
        raw=x.dump()
        state=json.loads(raw)
        for mutate in ('version','id','invalid'):
            changed=copy.deepcopy(state)
            if mutate=='version':
                changed['version']=1
            elif mutate=='id':
                changed['rows']['2']=changed['rows'].pop('1')
            else:
                changed['rows']['1']['invalid']=['direction']
            with self.assertRaises(RuleError):
                x.restore(json.dumps(changed,sort_keys=True,separators=(',',':')).encode())
            self.assertEqual(x.dump(),raw)
        with self.assertRaises(RuleError):
            x.observe('a',{'direction':12})

    def test_raw_order_witness(self):
        self.assertEqual(r.raw_order_witness()['current_records'],1)

    def test_policy_branches(self):
        self.assertEqual(decide([],'direction'),'wait')
        self.assertEqual(decide([],'quantity'),'check_stock')
        self.assertEqual(decide([],'coat'),'verify_identity')
        self.assertEqual(decide([],'access'),'hold')
        with self.assertRaises(ValueError):
            decide([],'not_a_policy')

if __name__=='__main__':
    unittest.main()
