import unittest
from radix_round import round_value
class Test(unittest.TestCase):
 def test_binary(self):
  a=round_value({'value':'1/3','base':2,'places':4,'mode':'half_even'});self.assertEqual(a['text'],'0.0101');self.assertEqual(a['rounded'],'5/16');self.assertEqual(a['error'],'-1/48')
 def test_ties(self):
  for mode,text in [('half_even','-0.2'),('half_away','-0.3')]:
   self.assertEqual(round_value({'value':'-1/4','base':10,'places':1,'mode':mode})['text'],text)
 def test_odd_base(self):
  for mode,text in [('half_even','0.2'),('half_away','0.2')]:
   self.assertEqual(round_value({'value':'1/2','base':3,'places':1,'mode':mode})['text'],text)
  self.assertEqual(round_value({'value':'5/6','base':3,'places':1,'mode':'half_even'})['text'],'0.2')
 def test_carry_zero(self):
  self.assertEqual(round_value({'value':'255/16','base':16,'places':0,'mode':'half_even'})['text'],'10')
  a=round_value({'value':'-0','base':36,'places':32,'mode':'half_even'});self.assertEqual(a['raw'],'-0');self.assertEqual(a['text'],'0.'+'0'*32)
 def test_reject(self):
  for b,p,m in [(1,1,'half_even'),(37,1,'half_even'),(2,33,'half_even'),(2,True,'half_even'),(2,0,'invalid')]:
   with self.assertRaises(ValueError):round_value({'value':'1/2','base':b,'places':p,'mode':m})
