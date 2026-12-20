import unittest
from research.oracle_integrity import corrected_snapshot, target_allowed, schedule_allowed, coordinates, edges


class OracleTests(unittest.TestCase):
    def test_snapshot_rule(self):
        def s(p, w, same=False):
            r={'p':{'supersedes':['o'] if same else [],'supersedes_fields':{'o':['x']}},
               'w':{'supersedes':['o'],'supersedes_fields':{}}}
            return {'records':r,'actor_records':{'a':[p,w]}}
        overlap=['WHOLE_FIELD_OVERLAP']
        self.assertFalse(corrected_snapshot(s('p','w'),overlap,'align'))
        self.assertTrue(corrected_snapshot(s('w','p'),overlap,'align'))
        self.assertTrue(corrected_snapshot(s('p','w',True),overlap,'align'))
        self.assertTrue(corrected_snapshot(s('p','w'),overlap,'restrict'))
        self.assertTrue(corrected_snapshot(s('p','w'),overlap+['WHOLE_DUPLICATE'],'align'))
        self.assertFalse(corrected_snapshot(s('p','w'),[],'align'))

    def test_target_rule(self):
        for a,b in [('both','none'),('none','z'),('xx','x'),('whole','whole'),('whole','x'),('x','x'),('xy','y')]:
            self.assertFalse(target_allowed(a,b,'align'))
        for a,b in [('none','x'),('x','none'),('x','y'),('y','whole')]:
            self.assertTrue(target_allowed(a,b,'align'))
        self.assertFalse(target_allowed('y','whole','restrict'))
        self.assertTrue(schedule_allowed(('x','whole'),('y','none'),'align'))
        self.assertFalse(schedule_allowed(('x','whole'),('y','x'),'align'))

    def test_coordinates(self):
        rows=list(coordinates())
        self.assertEqual(len(rows),1300)
        self.assertEqual(len(set(rows)),1300)
        self.assertEqual(edges(('both','xy'),('a','b')),
                         {'supersedes':['a'],'supersedes_fields':{'a':['x'],'b':['x','y']}})
        self.assertEqual(edges(('none','whole'),('a','b')),{'supersedes':['b'],'supersedes_fields':{}})
