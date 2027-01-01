import unittest
from rounded_total import evaluate
def lbl(x,p=0,m='half_even'):return dict(display=x,places=p,mode=m)
class Tests(unittest.TestCase):
 def test_disjoint(self):
  self.assertFalse(evaluate(dict(labels=[lbl('1'),lbl('2')],total=lbl('10')))['compatible'])
 def test_singleton(self):
  self.assertEqual(evaluate(dict(labels=[lbl('0')],total=lbl('1',0,'half_up')))['intersection'],dict(lower='1/2',upper='1/2',lower_closed=True,upper_closed=True))
  self.assertIsNone(evaluate(dict(labels=[lbl('0')],total=lbl('1')))['intersection'])
 def test_signed(self):
  r=evaluate(dict(labels=[lbl('1',0,'half_up'),lbl('-1',0,'half_up')],total=lbl('0')))
  self.assertEqual(r['attainable_total'],dict(lower='-1',upper='1',lower_closed=False,upper_closed=False))
  self.assertTrue(r['compatible'])
 def test_maximum(self):
  r=evaluate(dict(labels=[lbl('0.'+'0'*32,32)]*64,total=lbl('0.'+'0'*32,32)))
  self.assertTrue(r['compatible']);self.assertEqual(r['count'],64)
 def test_invalid(self):
  for x in [lbl('-0'),lbl('01'),lbl('0',True),lbl('0',0,'bad'),lbl('0.1',0)]:
   with self.subTest(x=x),self.assertRaises(ValueError):evaluate(dict(labels=[x],total=lbl('0')))
if __name__=='__main__':unittest.main()
