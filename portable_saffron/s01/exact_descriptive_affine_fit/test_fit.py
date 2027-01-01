import unittest
from affine_fit import fit
def row(x,y,role='fit'):return dict(x=str(x),y=str(y),role=role)
def d(rows,tol='0'):return dict(rows=rows,tolerance=tol)
class TestFit(unittest.TestCase):
 def test_exact(self):
  r=fit(d([row(0,1),row(1,3),row(2,5),row(3,7,'check')]));self.assertEqual(r['slope'],'2');self.assertEqual(r['intercept'],'1');self.assertEqual(r['fit_sse'],'0');self.assertEqual(r['check_within_tolerance'],1)
 def test_noisy(self):
  r=fit(d([row(0,0),row(1,2),row(2,1),row(2,4,'check')],'1'));self.assertEqual(r['slope'],'1/2');self.assertEqual(r['intercept'],'1/2');self.assertEqual(r['fit_sse'],'3/2');self.assertEqual(r['check_within_tolerance'],0)
 def test_offset(self):
  k=10**18;r=fit(d([row(k,0),row(k+1,2),row(k+2,4)]));self.assertEqual(r['slope'],'2');self.assertIsNone(r['naive_float_slope']);self.assertEqual(r['fit_sse'],'0')
 def test_refusal(self):
  for a in [d([row(1,0),row(1,1)]),d([row(0,1)]),d([row(0,1),row(1,2)],'-1'),d([row(0,1),row(1,2,'bad')]),d([row(0,'NaN'),row(1,2)])]:
   with self.assertRaises(ValueError):fit(a)
if __name__=='__main__':unittest.main()
