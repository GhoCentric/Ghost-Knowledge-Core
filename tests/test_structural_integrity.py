import copy
import unittest
from research.structural_integrity import shape_issues, identifier, id_list, record_shape


def fixture():
    return dict(snapshot_version=4, facts={'f': dict(subject='s', predicate='p', value=0, metadata={})},
                records={'obs_000001': dict(kind='observation', actor='a', fact_ref='f',
                         details={'x': 1}, source_record=None, source_actor=None,
                         supersedes=[], supersedes_fields={}, equivalent_to=None)},
                actor_records={'a': ['obs_000001']}, obs_counter=1, report_counter=0)


class ShapeTests(unittest.TestCase):
    def test_helpers(self):
        for value in (None, [], {}, 0, False, '', ' '):
            self.assertFalse(identifier(value))
        self.assertTrue(identifier('a'))
        self.assertTrue(id_list([]))
        self.assertTrue(id_list(['a']))
        self.assertFalse(id_list([[]]))
        self.assertFalse(id_list('a'))

    def test_records(self):
        r = fixture()['records']['obs_000001']
        self.assertTrue(record_shape(r))
        self.assertTrue(record_shape(dict(r, kind='report', source_record='obs', source_actor='a',
                                          equivalent_to='rep', supersedes_fields={'obs': ['x']})))
        for mutant in ([], {}, dict(r, kind=[]), dict(r, actor=[]), dict(r, fact_ref=[]),
                       dict(r, details=[]), dict(r, details={}), dict(r, supersedes=[[]]),
                       dict(r, supersedes_fields=[]), dict(r, supersedes_fields={'': ['x']}),
                       dict(r, supersedes_fields={'obs': []}), dict(r, supersedes_fields={'obs': [[]]}),
                       dict(r, equivalent_to=[]), dict(r, source_record='obs'),
                       dict(r, source_actor='a'), dict(r, kind='report', source_record=[], source_actor='a'),
                       dict(r, kind='report', source_record='obs', source_actor=[])):
            self.assertFalse(record_shape(mutant), mutant)

    def test_envelope(self):
        self.assertEqual(shape_issues(fixture()), ())
        self.assertEqual(shape_issues([]), ('envelope',))
        self.assertEqual(shape_issues({}), ('envelope',))
        for key, value in [('snapshot_version',4.0), ('snapshot_version',3), ('obs_counter', True),
                           ('report_counter', -1), ('facts', []), ('records', None), ('actor_records', 'x')]:
            s=fixture(); s[key]=value
            self.assertEqual(shape_issues(s), (('version' if key=='snapshot_version' else key),))

    def test_nested(self):
        s=fixture()
        for f in ([], {}, dict(s['facts']['f'], subject=[]), dict(s['facts']['f'], predicate=[]),
                  dict(s['facts']['f'], metadata=[])):
            q=copy.deepcopy(s); q['facts']['f']=f
            self.assertEqual(shape_issues(q), ('fact:f',))
        q=copy.deepcopy(s); q['facts']['']=q['facts'].pop('f')
        self.assertEqual(shape_issues(q), ('fact:',))
        q=copy.deepcopy(s); q['records']['']=q['records'].pop('obs_000001')
        self.assertEqual(shape_issues(q), ('record:',))
        q=copy.deepcopy(s); q['records']['obs_000001']=[]
        self.assertEqual(shape_issues(q), ('record:obs_000001',))
        q=copy.deepcopy(s); q['actor_records']['']=q['actor_records'].pop('a')
        self.assertEqual(shape_issues(q), ('index:',))
        q=copy.deepcopy(s); q['actor_records']['a']=[[]]
        self.assertEqual(shape_issues(q), ('index:a',))
        q['records']['obs_000001']=[]
        self.assertEqual(shape_issues(q), ('index:a','record:obs_000001'))
