import unittest
from copy import deepcopy
from ghost_knowledge import core
from research.integrated_qualification import guarded_world


class TestIntegratedQualification(unittest.TestCase):
    def test_boundary(self):
        cls = guarded_world(core)
        world = cls()
        snapshot = world.snapshot()
        self.assertIsInstance(cls.restore(snapshot), cls)
        self.assertEqual(cls.restore(snapshot).snapshot(), snapshot)
        invalid = dict(snapshot, snapshot_version=3)
        with self.assertRaisesRegex(core.KnowledgeError, "v4 structural"):
            cls.restore(invalid)
        self.assertEqual(invalid['snapshot_version'], 3)

    def test_chronology(self):
        cls = guarded_world(core, chronology=True)
        world = cls()
        world.fact('f', subject='s', predicate='p', value=1)
        world.observe('a', 'f', details={'x': 1})
        world.observe('a', 'f', details={'x': 2})
        s = world.snapshot()
        self.assertEqual(cls.restore(s).snapshot(), s)
        bad = deepcopy(s)
        bad['actor_records']['a'].reverse()
        self.assertEqual(guarded_world(core).restore(bad).snapshot(), bad)
        with self.assertRaisesRegex(core.KnowledgeError, "chronological"):
            cls.restore(bad)
        self.assertEqual(bad['actor_records']['a'], list(reversed(s['actor_records']['a'])))
