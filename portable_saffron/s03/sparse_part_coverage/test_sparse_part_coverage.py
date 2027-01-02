import unittest
from sparse_part_coverage import *
B=dict(header_units=0,row_units=[0]*6,row_limit=1,unit_limit=1)
P=[project(p) for p in plan(B)['parts']]
class Tests(unittest.TestCase):
 def test_states(self):
    x=coverage(dict(budget=B,slots=[{},dict(receipt=None),dict(receipt=' '),dict(receipt=True),dict(receipt=P[4]),dict(receipt=P[4])]))
    self.assertEqual(x['states'],dict(absent=1,null=1,blank=1,invalid=1,matched=1,mismatch=1))
    self.assertEqual(x['matched_rows'],1);self.assertEqual(x['matched_literal_units'],0);self.assertEqual(x['matched_row_fraction'],'1/6');self.assertIsNone(x['full_reconciliation'])
    self.assertIn('part',x['details'][-1]['different_fields'])
 def test_full(self):
    x=coverage(dict(budget=B,slots=[{'receipt':p} for p in P]));self.assertTrue(x['full_canonical_match']);self.assertTrue(x['full_reconciliation']['canonical_match'])
 def test_no_observation(self):
    x=coverage(dict(budget=B,slots=[{}]*6));self.assertEqual(x['matched_rows'],0);self.assertIsNone(x['full_reconciliation'])
 def test_refuse_schema(self):
    for ss in ([],[None]*6,[{'x':1}]*6):
        with self.assertRaises(ValueError):coverage(dict(budget=B,slots=ss))
if __name__=='__main__':unittest.main()
