import unittest
from system_round import display
def d(A,b,digits=2,mode='half_even',tol='0'):
 return dict(system=dict(matrix=[[str(x) for x in row] for row in A],rhs=[str(x) for x in b]),digits=digits,mode=mode,tolerance=str(tol))
class Test(unittest.TestCase):
 def test_round_error(self):
  r=display(d([[3]],[1]));self.assertEqual(r['display'],['0.33']);self.assertEqual(r['rounded_residual'],['-1/100']);self.assertFalse(r['rounded_satisfies_exact']);self.assertFalse(r['rounded_within_tolerance'])
  self.assertTrue(display(d([[3]],[1],tol='0.01'))['rounded_within_tolerance'])
 def test_ties(self):
  self.assertEqual(display(d([[2]],[-5],0))['display'],['-2']);self.assertEqual(display(d([[2]],[-5],0,'half_up'))['display'],['-3'])
 def test_status(self):
  r=display(d([[1,2]],[3]));self.assertEqual(r['status'],'underdetermined');self.assertEqual(r['display'],['3.00','0.00']);self.assertTrue(r['rounded_satisfies_exact'])
  r=display(d([[1],[1]],[1,2]));self.assertIsNone(r['display']);self.assertIsNone(r['rounded_residual'])
 def test_refusal(self):
  for a in [d([[1]],[1],19),d([[1]],[1],0,'bad'),d([[1]],[1],tol='-1')]:
   with self.assertRaises(ValueError):display(a)
if __name__=='__main__':unittest.main()
