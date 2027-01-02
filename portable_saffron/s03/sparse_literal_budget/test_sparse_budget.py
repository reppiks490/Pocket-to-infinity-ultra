import unittest
from sparse_budget import coverage
def c(rows,limit=10):return coverage(dict(header_units=1,rows=rows,row_limit=2,unit_limit=limit))
class Tests(unittest.TestCase):
 def test_states(self):
    a=c([{},{"units":None},{"units":" "},{"units":True},{"units":0},{"units":7},{},{"units":2}])
    self.assertEqual(a['coverage'],dict(absent=2,null=1,blank=1,invalid=1,observed=3))
    self.assertEqual(a['known_data_units'],9);self.assertIsNone(a['full_plan'])
    self.assertEqual([(r['start'],r['end_exclusive']) for r in a['observed_runs']],[(4,6),(7,8)])
 def test_complete(self):
    a=c([{'units':0},{'units':9},{'units':1}]);self.assertTrue(a['complete']);self.assertEqual(a['full_plan']['part_count'],2)
 def test_infeasible(self):
    a=c([{'units':10},{},{'units':0}]);self.assertEqual(a['known_infeasible_rows'],[0]);self.assertIsNone(a['observed_runs'][0]['plan']);self.assertIsNone(a['full_plan'])
    self.assertIsNone(c([{'units':10}])['full_plan'])
 def test_no_observation(self):
    a=c([{},{}]);self.assertEqual(a['known_data_units'],0);self.assertEqual(a['observed_runs'],[]);self.assertIsNone(a['full_plan'])
 def test_refusals(self):
    for rows in ([],[None],[{'cost':0}],[{}]*513):
        with self.assertRaises(ValueError):c(rows)
    with self.assertRaises(ValueError):c([{}],0)
if __name__=='__main__':unittest.main()
