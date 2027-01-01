import unittest
from preimage import interval
class Tests(unittest.TestCase):
 def test_even(self):
  r=interval('2',0,'half_even');self.assertEqual((r['lower'],r['upper'],r['lower_closed'],r['upper_closed']),('3/2','5/2',True,True))
  r=interval('3',0,'half_even');self.assertEqual((r['lower_closed'],r['upper_closed']),(False,False))
 def test_up(self):
  for v,b in [('3',(True,False)),('-3',(False,True)),('0',(False,False))]:
   r=interval(v,0,'half_up');self.assertEqual((r['lower_closed'],r['upper_closed']),b)
 def test_zero(self):
  r=interval('0.00',2,'half_even');self.assertEqual((r['lower'],r['upper'],r['quantum']),('-1/200','1/200','1/100'));self.assertTrue(r['lower_closed'] and r['upper_closed'])
 def test_max(self):
  d='9'*95+'.'+'9'*32;r=interval(d,32,'half_even');self.assertEqual(r['quantum'],'1/'+'1'+'0'*32);self.assertFalse(r['lower_closed'])
 def test_refusal(self):
  for v,p,m in [('-0',0,'half_even'),('01',0,'half_even'),('1.0',2,'half_up'),('1',True,'half_up'),('0',33,'half_up'),('0',0,'floor'),('1' *129,0,'half_even')]:
   with self.assertRaises(ValueError):interval(v,p,m)
if __name__=='__main__':unittest.main()
