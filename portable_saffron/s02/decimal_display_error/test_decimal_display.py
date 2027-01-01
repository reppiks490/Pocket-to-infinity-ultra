import unittest
from fractions import Fraction
from decimal_display import rounded,evaluate
class Test(unittest.TestCase):
 def test_ties(self):
  for raw,even,up in [('1/2','0','1'),('-1/2','0','-1'),('5/2','2','3'),('-5/2','-2','-3'),('7/2','4','4')]:
   self.assertEqual(rounded(Fraction(raw),0,'half_even')['display'],even);self.assertEqual(rounded(Fraction(raw),0,'half_up')['display'],up)
 def test_near_zero(self):
  for raw,display in [('-0.004','0.00'),('-0.005','0.00'),('-0.006','-0.01'),('0.005','0.00')]:
   r=rounded(Fraction(raw),2,'half_even');self.assertEqual(r['display'],display);self.assertLessEqual(abs(Fraction(r['error'])),Fraction(1,200))
 def test_reconcile(self):
  r=evaluate({'values':['1/3','1/8','-1/8','0'],'places':2,'mode':'half_even'})
  self.assertEqual(r['exact_count'],1);self.assertEqual(r['rounded_count'],3);self.assertEqual(r['records'][0]['error'],'-1/300')
  self.assertEqual(r['records'][1]['tie'],True);self.assertEqual(r['records'][2]['error'],'1/200')
 def test_max(self):
  r=evaluate({'values':['1/549755813888']*128,'places':40,'mode':'half_up'});self.assertEqual(r['exact_count'],128)
  self.assertEqual(r['records'][0]['display'],'0.0000000000018189894035458564758300781250')
 def test_refusal(self):
  for d in [{'values':['1'],'places':-1,'mode':'half_even'},{'values':['1'],'places':2,'mode':'bankers'},{'values':['1'],'places':True,'mode':'half_even'},{'values':['1/0'],'places':2,'mode':'half_up'},{'values':[],'places':2,'mode':'half_up'}]:
   with self.assertRaises(ValueError):evaluate(d)
if __name__=='__main__':unittest.main()
