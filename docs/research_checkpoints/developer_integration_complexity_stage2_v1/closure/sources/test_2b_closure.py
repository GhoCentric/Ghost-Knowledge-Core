"""Apply the already-frozen differential corpus to the combined module itself."""
import unittest
from unittest.mock import patch
import test_2b
from ghost_knowledge_combined import api as combined

class Closure(unittest.TestCase):
    def test_combined_exact_boundary_corpus(self):
        with patch.object(test_2b,'boundary',combined):
            test_2b.Tests().test_exact_boundaries()
        # Fallback container passes node/type/individual string bounds but
        # exceeds aggregate compact JSON bytes. Exercise the exact error.
        for value,limit in (([0,0],2),({'a':1},3),([['a']],3)):
            expected=test_2b.outcome(test_2b.original._bounded,value,limit)
            self.assertEqual(expected,('error','JSON byte budget exceeded'))
            self.assertEqual(test_2b.outcome(combined._bounded,value,limit),expected)

if __name__=='__main__': unittest.main()
