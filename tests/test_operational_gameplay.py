import unittest
from unittest.mock import patch
import tracemalloc
from ghost_knowledge import KnowledgeWorld
from research.release_candidate_v5 import KnowledgeWorld as V5
from research.operational_gameplay import (
    Profile, PROFILES, run, route, timing, query_actor, fingerprint, normalized
)


class OperationalGameplayTests(unittest.TestCase):
    def test_profiles_and_reference(self):
        self.assertEqual([p.population for p in PROFILES], [100,1000,10000,1000,1000])
        for p in PROFILES:
            self.assertEqual(p.frames % p.checkpoint_every, 0)
            self.assertEqual(len(set(route(p,0))),3)
        self.assertEqual(timing([1,2,3,4],3),dict(samples=4,median_ns=2.5,p95_ns=4,max_ns=4,above_reference=1,reference_ns=3))
        self.assertEqual(fingerprint(normalized({"snapshot_version":4,"x":1})),
                         fingerprint(normalized({"snapshot_version":5,"x":1})))
        self.assertEqual(query_actor(PROFILES[-1],10,3),1)

    def test_distributed_and_hotspot_match(self):
        for hot in (False,True):
            p=Profile("small",12,6,3,2,3,hot)
            a=run(KnowledgeWorld,p)
            b=run(V5,p,memory=True)
            c=run(V5,p)
            self.assertEqual(a["semantic"],b["semantic"])
            self.assertEqual(b["semantic"],c["semantic"])
            self.assertEqual(a["semantic"]["checkpoints"][-1]["records"],60)
            self.assertEqual(a["semantic"]["retry_calls"],12)
            self.assertEqual(len(a["telemetry"]["frames_ns"]),6)
            self.assertEqual(a["memory"],[])
            self.assertEqual(len(b["memory"]),6)
            self.assertEqual(b["memory"][-1]["stage"],"after_restart")
            self.assertFalse(tracemalloc.is_tracing())
            if hot:
                self.assertEqual(a["semantic"]["checkpoints"][-1]["max_actor_records"],25)

    def test_memory_cleanup_on_failure(self):
        with patch("research.operational_gameplay._run",side_effect=RuntimeError("injected")):
            with self.assertRaisesRegex(RuntimeError,"injected"):
                run(V5,PROFILES[0],memory=True)
        self.assertFalse(tracemalloc.is_tracing())
