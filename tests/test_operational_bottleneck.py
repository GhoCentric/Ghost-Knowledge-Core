import unittest
from research.release_candidate_v5 import KnowledgeWorld, KnowledgeError
from ghost_knowledge import KnowledgeWorld as Protected
from research.operational_gameplay import Profile
from research.operational_bottleneck import Probe, instrument, measured_run, CACHE_CAPACITY


class OperationalBottleneckTests(unittest.TestCase):
    def test_matched_frozen_workload(self):
        for hot in (False,True):
            p=Profile("small",12,6,3,2,3,hot)
            for world in (Protected,KnowledgeWorld):
                a=measured_run(world,p,False)
                b=measured_run(world,p,True,memory=True)
                self.assertEqual(a["semantic"],b["semantic"])
                self.assertEqual(a["attribution"]["operations"]["retry"]["count"],12)
                self.assertEqual(b["attribution"]["operations"]["correction"]["count"],12)
                self.assertLessEqual(b["attribution"]["max_cache_entries"],CACHE_CAPACITY)
                self.assertEqual(a["attribution"]["max_cache_entries"],0)

    def test_cache_invalidation_and_restore(self):
        p=Probe()
        W=instrument(KnowledgeWorld,p,True)
        w=W()
        w.fact("f",subject="x",predicate="p",value=True)
        rid=w.observe("a","f",details={"x":1})
        self.assertTrue(w.view("a",current_only=True).has("x",1))
        self.assertTrue(w.view("a",current_only=True).has("x",1))
        self.assertFalse(w.view("b",current_only=True).has("x",1))
        heard=w.report("a","b",rid)
        self.assertTrue(w.view("b",current_only=True).has("x",1))
        w.observe("b","f",details={"x":2},supersedes=[heard])
        self.assertFalse(w.view("b",current_only=True).has("x",1))
        self.assertTrue(w.view("b",current_only=False).has("x",1))
        self.assertFalse(w.view("b",current_only=True).has("x",1))
        w.fact("g",subject="x",predicate="q",value=False)
        self.assertEqual(len(w.cache),0)
        w.view("b",current_only=True)
        before=w.snapshot()
        with self.assertRaises(KnowledgeError):
            w.report("b","a","missing")
        self.assertEqual(w.snapshot(),before)
        self.assertEqual(len(w.cache),1)
        restored=W.restore(before)
        self.assertEqual(len(restored.cache),0)
        self.assertEqual(restored.snapshot(),before)
        self.assertTrue(restored.view("b",current_only=True).has("x",2))
        self.assertGreater(p.report()["operations"]["view_reuse"]["count"],0)
        self.assertEqual(p.max_cache_entries,CACHE_CAPACITY)
