import unittest
from interval_round import report
def r(a,b,d=0,m='half_even'):return report(dict(lower=a,upper=b,digits=d,mode=m))
class TestRound(unittest.TestCase):
 def test_ties(self):
  for a,b,expected in [('5/2','5/2','2'),('-5/2','-5/2','-2'),('7/2','7/2','4'),('-7/2','-7/2','-4')]:self.assertEqual(r(a,b)['certified'],expected)
  self.assertEqual(r('-5/2','-5/2',m='half_up')['certified'],'-3')
 def test_ambiguous(self):
  v=r('2499/1000','2501/1000');self.assertIsNone(v['certified']);self.assertEqual((v['outward_lower'],v['outward_upper']),('2','3'))
 def test_bound(self):
  v=r('141421356237/50000000000','70710678119/25000000000',8);self.assertEqual(v['certified'],'2.82842712');self.assertEqual((v['outward_lower'],v['outward_upper']),('2.82842712','2.82842713'))
 def test_negative(self):
  v=r('-11/10','-1/10');self.assertEqual((v['outward_lower'],v['outward_upper']),('-2','0'));self.assertIsNone(v['certified'])
 def test_refusal(self):
  for a,b,d,m in [('2','1',0,'half_even'),('1/0','1',0,'half_even'),('1','2',19,'half_even'),('1','2',0,'unknown'),('01','2',0,'half_even')]:
   with self.assertRaises(ValueError):r(a,b,d,m)
if __name__=='__main__':unittest.main()
