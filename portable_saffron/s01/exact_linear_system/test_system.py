import unittest
from linear_system import solve
def data(a,b):return dict(matrix=[[str(x) for x in row] for row in a],rhs=[str(x) for x in b])
class Test(unittest.TestCase):
 def test_unique(self):
  r=solve(data([[2,1],[1,-1]],[5,1]));self.assertEqual(r['status'],'unique');self.assertEqual(r['particular'],['2','1']);self.assertEqual(r['residual'],['0','0'])
 def test_free(self):
  r=solve(data([[1,2,3],[2,4,6]],[4,8]));self.assertEqual(r['status'],'underdetermined');self.assertEqual(r['rank'],1);self.assertEqual(r['particular'],['4','0','0']);self.assertEqual(r['nullspace'],[['-2','1','0'],['-3','0','1']])
 def test_inconsistent(self):
  r=solve(data([[1,2],[2,4]],[4,9]));self.assertEqual(r['status'],'inconsistent');self.assertIsNone(r['particular']);self.assertEqual(r['contradiction']['rhs'],'1')
 def test_precision(self):
  k=10**18;r=solve(data([[k,k],[k,k+1]],[2*k,2*k+1]));self.assertEqual(r['particular'],['1','1']);self.assertTrue(r['float_row_collisions'])
 def test_refusal(self):
  for d in [data([],[]),data([[1],[1,2]],[1,2]),data([[1]],[1,2]),data([['NaN']],[1]),data([[0]*13],[0])]:
   with self.assertRaises(ValueError):solve(d)
if __name__=='__main__':unittest.main()
