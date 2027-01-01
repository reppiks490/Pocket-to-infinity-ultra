import unittest
from fractions import Fraction as F
from cdf_display import evaluate
def run(rows,p,m):return evaluate(dict(items=[dict(point=x,a=a,b=b) for x,a,b in rows],places=p,mode=m))
class Test(unittest.TestCase):
 def test_ties(self):
  a=[('0','1','0'),('2','1','1'),('5','0','1')]
  for m,d in [('half_even','2'),('half_up','3')]:self.assertEqual(run(a,0,m)['presentation']['area_display'],d)
 def test_drift(self):
  r=run([('0','1','0'),('2','1','1'),('5','0','1')],0,'half_even')['presentation'];self.assertEqual(r['rounded_cdf_area'],'3');self.assertEqual(r['area_error'],'1/2');self.assertEqual(r['area_error_bound'],'5')
 def test_negative(self):
  r=run([('0','0','1'),('1','1','1')],1,'half_even');self.assertEqual(r['presentation']['rows'][0]['difference_display'],'-0.5')
 def test_zero(self):self.assertIsNone(run([('0','0','1')],2,'half_up')['presentation']['area_error'])
 def test_refusal(self):
  for p,m in [(-1,'half_up'),(33,'half_up'),(True,'half_up'),(0,'x')]:
   with self.assertRaises(ValueError):run([('0','1','1')],p,m)
if __name__=='__main__':unittest.main()
