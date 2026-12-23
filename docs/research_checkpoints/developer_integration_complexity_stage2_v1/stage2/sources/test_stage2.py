import unittest
from unittest.mock import patch
import stage2_run as r
from stage2_corpus import CASES
from policy_stage2 import Policy
from ghost_stage2 import Ghost
from conventional_stage2 import Conventional

class Stage2Tests(unittest.TestCase):
    def test_both_scenarios_and_regression(self):
        r.regress()
        for name in CASES:
            a,b=(r.run(name,backend) for backend in r.CLASSES)
            for key in ('trace','counts','records'):
                self.assertEqual(a[key],b[key])

    def test_scope_fault(self):
        for cls,b in ((Ghost,'ghost'),(Conventional,'conventional')):
            with patch.object(cls,'scoped_view',lambda self,actor,fact:self.view(actor)):
                with self.assertRaisesRegex(AssertionError,'scope'):
                    r.run('dynamic_fact_isolation',b)

    def test_policy_fault(self):
        with patch.object(Policy,'permits',return_value=True):
            with self.assertRaises(AssertionError):
                r.run('faction_rule_change','ghost')

    def test_detached_scoped_payload_and_register(self):
        for cls in (Ghost,Conventional):
            x=cls({'route':('a','b','c')})
            x.register('other','a','b','c')
            x.observe('a',{'direction':'west'},fact='other')
            result=x.scoped_view('a','other')
            result[0]['details']['direction']='north'
            self.assertEqual(x.scoped_view('a','other')[0]['details']['direction'],'west')
            before=x.dump()
            with self.assertRaises(x.error):
                x.register('other','a','b','z')
            self.assertEqual(x.dump(),before)

if __name__=='__main__':
    unittest.main()
