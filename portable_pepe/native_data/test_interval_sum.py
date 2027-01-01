import unittest
from interval_sum import evaluate
def row(a,b,c=True,d=True):return dict(lower=str(a),upper=str(b),lower_closed=c,upper_closed=d)
class TestSum(unittest.TestCase):
 def test_cancellation(self):
  s=evaluate(dict(intervals=[row(10**22,10**22+1),row(-10**22,-10**22+1)],target='1'))
  self.assertEqual(s['attainable_total'],row(0,2));self.assertTrue(s['compatible'])
 def test_open_ends(self):
  for t,want in [('0',False),('1/3',True),('1',False),('2',False)]:
   with self.subTest(t=t):self.assertEqual(evaluate(dict(intervals=[row(0,'1/2',False,True),row(0,'1/2',True,False)],target=t))['compatible'],want)
 def test_point(self):
  self.assertTrue(evaluate(dict(intervals=[row(4,4),row(-4,-4)],target='0'))['compatible'])
 def test_maximum(self):
  s=evaluate(dict(intervals=[row('1/3','2/3')]*64,target='32'))
  self.assertEqual(s['attainable_total'],row('64/3','128/3'));self.assertTrue(s['compatible'])
 def test_refusals(self):
  for x in [[],[row(1,0)],[row(1,1,False)],[row('1/0',1)],[row(0,1,'false')],[row(0,1)]*65]:
   with self.subTest(x=x),self.assertRaises(ValueError):evaluate(dict(intervals=x,target='0'))
if __name__=='__main__':unittest.main()
