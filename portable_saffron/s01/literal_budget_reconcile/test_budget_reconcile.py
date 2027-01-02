import unittest
from budget_reconcile import *
B=dict(header_units=1,row_units=[4,5,0,8],row_limit=2,unit_limit=10)
def check(obs):return reconcile(dict(budget=B,observed_parts=obs))
def part(p,a,z,count,units):return dict(part=p,start=a,end_exclusive=z,data_rows=count,literal_units=units)
class Tests(unittest.TestCase):
 def test_canonical(self):
    x=check([project(p) for p in plan(B)['parts']]);self.assertTrue(x['canonical_match']);self.assertTrue(x['feasible_ordered'])
 def test_noncanonical(self):
    x=check([part(1,0,1,1,5),part(2,1,3,2,6),part(3,3,4,1,9)])
    self.assertTrue(x['feasible_ordered']);self.assertFalse(x['canonical_match'])
 def test_mutation(self):
    x=check([part(1,0,2,2,9),part(2,2,4,2,9)])
    self.assertTrue(x['coverage_complete']);self.assertFalse(x['feasible_ordered']);self.assertEqual(x['receipts'][0]['issues'],['literal_count'])
 def test_gap_overlap_order(self):
    x=check([part(1,0,2,2,10),part(1,1,2,1,6)])
    self.assertEqual(x['overlapping_rows'],[1]);self.assertEqual(x['missing_rows'],[2,3]);self.assertIn('duplicate_part',x['receipts'][1]['issues'])
 def test_bounds(self):
    x=check([part(1,0,4,4,18)])
    self.assertIn('row_budget',x['receipts'][0]['issues']);self.assertIn('unit_budget',x['receipts'][0]['issues'])
    self.assertEqual(check([part(1,9,10,1,0)])['missing_rows'],list(range(4)))
 def test_empty_max_and_schema(self):
    self.assertEqual(check([])['covered_rows'],0)
    b=dict(header_units=0,row_units=[0]*512,row_limit=1,unit_limit=1)
    x=reconcile(dict(budget=b,observed_parts=[project(p) for p in plan(b)['parts']]))
    self.assertTrue(x['canonical_match']);self.assertEqual(x['covered_rows'],512)
    for v in ([{}],[part(True,0,1,1,5)],[part(-1,0,1,1,5)], [part(1,0,1,1,5)]*513):
        with self.assertRaises(ValueError):check(v)
if __name__=='__main__':unittest.main()
