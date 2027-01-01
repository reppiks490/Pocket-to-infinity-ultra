import unittest
from curve_round import reconcile
def a(points,places=0,mode='half_even'):return dict(curve=dict(points=[dict(x=x,y=y) for x,y in points],queries=[]),places=places,mode=mode)
class Test(unittest.TestCase):
 def test_conserve(self):
  r=reconcile(a([('0','1'),('1','0'),('2','1'),('3','0')]))
  self.assertEqual(r['exact_area'],'3/2');self.assertEqual(r['rounded_total'],'2');self.assertEqual(r['independent_sum'],'0');self.assertEqual([x['conserved_display'] for x in r['segments']],['1','1','0'])
 def test_negative(self):
  r=reconcile(a([('0','-1'),('1','0'),('2','-1'),('3','0')]))
  self.assertEqual(r['rounded_total'],'-2');self.assertEqual([x['conserved_display'] for x in r['segments']],['0','-1','-1'])
  self.assertEqual(reconcile(a([('0','-1'),('1','0')],mode='half_up'))['rounded_total'],'-1')
 def test_refuse(self):
  for p,m in [(7,'half_even'),(True,'half_even'),(2,'nearest')]:
   with self.assertRaises(ValueError):reconcile(a([('0','0'),('1','1')],p,m))
if __name__=='__main__':unittest.main()
