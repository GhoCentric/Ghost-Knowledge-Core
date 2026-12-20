import unittest
from copy import deepcopy
from research.migration_integrity import legacy_projection, erased_relations, rollback_status


class MigrationTests(unittest.TestCase):
    def test_projection(self):
        state={'snapshot_version':1,'records':{'r':{'supersedes':['o'],'supersedes_fields':{'o':['x']},'equivalent_to':'q'}}}
        before=deepcopy(state)
        normalized=legacy_projection(state)
        self.assertEqual(normalized['snapshot_version'],4)
        self.assertEqual(normalized['records']['r'],{'supersedes':[],'supersedes_fields':{},'equivalent_to':None})
        self.assertEqual(state,before)
        for version in (2,3):
            s=dict(state,snapshot_version=version)
            self.assertEqual(legacy_projection(s)['records']['r']['supersedes'],['o'])
        with self.assertRaises(ValueError):
            legacy_projection(dict(state,snapshot_version=4))

    def test_erased_relations(self):
        before={'records':{'r':{'supersedes':['o'],'supersedes_fields':{'o':['x']},'equivalent_to':'q'},
                           's':{'supersedes':[]},'t':{}}}
        self.assertEqual(erased_relations(before,before),())
        after={'records':{'r':{'supersedes':['o'],'supersedes_fields':{},'equivalent_to':None}}}
        self.assertEqual(erased_relations(before,after),(('r','equivalent_to'),('r','supersedes_fields')))
        self.assertEqual(erased_relations(before,{'records':{}}),(('r','equivalent_to'),('r','supersedes'),('r','supersedes_fields')))

    def test_rollback(self):
        for args,expected in [((False,False,False,False),'upgrade_rejected'),
                              ((True,False,False,False),'upgrade_changed'),
                              ((True,True,False,False),'rollback_rejected'),
                              ((True,True,True,False),'rollback_changed'),
                              ((True,True,True,True),'roundtrip_exact')]:
            self.assertEqual(rollback_status(*args),expected)
