import unittest
from weighted_range import evaluate
def row(a,b,c,d):return dict(value_low=str(a),value_high=str(b),weight_low=str(c),weight_high=str(d))
def go(*rs):return evaluate(dict(rows=list(rs)))
class Tests(unittest.TestCase):
 def test_variable(self):
  r=go(row(0,1,1,3),row(4,5,1,3));self.assertEqual((r['minimum'],r['maximum']),('1','4'))
 def test_zero(self):
  r=go(row(-2,3,0,1),row(10,12,0,2),row(-999,999,0,0))
  self.assertTrue(r['zero_total_possible']);self.assertEqual((r['minimum'],r['maximum']),('-2','12'))
  self.assertIsNone(go(row(0,1,0,0))['minimum'])
 def test_cancellation(self):
  n=10**20;r=go(row(n,n+1,1,1),row(-n,-n+1,1,1));self.assertEqual((r['minimum'],r['maximum']),('0','1'))
 def test_max(self):
  rs=[row(i,i+1,1,2) for i in range(64)];r=go(*rs);q=go(*reversed(rs));self.assertEqual((r['minimum'],r['maximum']),(q['minimum'],q['maximum']))
 def test_refusals(self):
  for rs in [[],[row(2,1,0,1)],[row(1,2,-1,1)],[row(1,2,2,1)],[row('1/0',2,1,1)],[row(1,2,1,2)]*65]:
   with self.assertRaises(ValueError):go(*rs)
if __name__=='__main__':unittest.main()
