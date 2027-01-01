import unittest
from fractions import Fraction as F
from level_display import evaluate
def run(rows,p,m):return evaluate(dict(points=[dict(x=x,y=y) for x,y in rows],target='0',places=p,mode=m))
class Test(unittest.TestCase):
 def test_signed_ties(self):
  for m,want in [('half_even','0'),('half_up','-1')]:
   r=run([('-1','-1'),('0','1')],0,m);self.assertEqual(r['presentation']['rows'][0]['lower_display'],want)
 def test_collapsed(self):
  r=run([('1/10','0'),('2/10','0')],0,'half_even');self.assertTrue(r['presentation']['rows'][0]['collapsed_interval']);self.assertEqual(r['components'][0]['kind'],'interval')
 def test_touching_display(self):
  r=run([('0','0'),('1/10','1'),('2/10','0')],0,'half_even');self.assertEqual(r['component_count'],2);self.assertTrue(r['presentation']['rows'][1]['touches_previous_display'])
 def test_bound(self):
  r=run([('-1/3','0'),('2/7','0')],2,'half_even');p=r['presentation'];x=p['rows'][0]
  self.assertLessEqual(abs(F(x['width_error'])),F(p['width_error_bound']))
 def test_refusal(self):
  for p,m in [(-1,'half_up'),(33,'half_up'),(True,'half_up'),(0,'x')]:
   with self.assertRaises(ValueError):run([('0','0')],p,m)
if __name__=='__main__':unittest.main()
