import unittest
from collections import UserDict

from research.runtime_boundary import reference_issues


class RuntimeBoundaryTests(unittest.TestCase):
    def test_identifiers(self):
        self.assertEqual(reference_issues('observe', {'fact_id': 'f'}), ())
        self.assertEqual(reference_issues('truth', {'fact_id': []}), ('fact_id',))
        self.assertEqual(reference_issues('truth', {'fact_id': 'f'}), ())
        self.assertEqual(reference_issues('report', {'source_id': {}}), ('source_id',))
        self.assertEqual(reference_issues('report', {'source_id': 'r'}), ())
        self.assertEqual(reference_issues('fact', {}), ())

    def test_whole(self):
        for value in (None, [], ['r'], ['r', 'r']):
            self.assertEqual(reference_issues('observe', {'fact_id': 'f', 'supersedes': value}), ())
        for value in ('r', {}, [None], [[]], ['']):
            self.assertEqual(reference_issues('observe', {'fact_id': 'f', 'supersedes': value}), ('supersedes',))

    def test_fields(self):
        for value in (None, {}, {'r': ['x']}, {'r': ['x','x']}, UserDict({'r': ['x']})):
            self.assertEqual(reference_issues('report', {'source_id': 'r', 'supersedes_fields': value}), ())
        for value in ([], 'r', {'': ['x']}, {'r': []}, {'r': [[]]}, {'r': ['x', '']}, {'r': 'x'}):
            self.assertEqual(reference_issues('report', {'source_id': 'r', 'supersedes_fields': value}), ('supersedes_fields',))

    def test_combined_and_delegated_semantics(self):
        self.assertEqual(reference_issues('report', {'source_id': [], 'supersedes': [[]],
                                                     'supersedes_fields': {'x': [{}]}}),
                         ('source_id', 'supersedes', 'supersedes_fields'))
        self.assertEqual(reference_issues('observe', {'fact_id': 'absent', 'actor': [],
                                                      'details': {}, 'supersedes': ['absent']}), ())
        self.assertEqual(reference_issues('view', {'actor': []}), ())
