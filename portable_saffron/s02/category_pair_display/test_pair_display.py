import unittest
from pair_display import evaluate,round_pct
def d(counts,p=2,m='half_even'):return dict(categories=[dict(id=f'C{i}',count=k) for i,k in enumerate(counts)],places=p,mode=m)
class Test(unittest.TestCase):
 def test_ties(self):
  self.assertEqual(round_pct('1/8',0,'half_even'),'12');self.assertEqual(round_pct('1/8',0,'half_up'),'13')
 def test_drift(self):
  r=evaluate(d([1,1,1]));self.assertEqual(r['reconciliation']['share_sum_drift'],'-1/100')
  r=evaluate(d([1,3],0,'half_up'));self.assertEqual(r['percentage_display']['same_with_replacement'],'63');self.assertEqual(r['reconciliation']['with_complement_drift'],'1')
 def test_undefined(self):
  r=evaluate(d([0]));self.assertTrue(all(x is None for x in r['reconciliation'].values()))
  r=evaluate(d([1]));self.assertIsNone(r['percentage_display']['same_without_replacement']);self.assertEqual(r['rows'][0]['share_pct'],'100.00')
 def test_max(self):
  r=evaluate(d([999999999999]*128,40));self.assertEqual(r['rows'][0]['share_pct'],'0.7812500000000000000000000000000000000000')
 def test_refusals(self):
  for v in ({},d([1],41),d([1],True),d([1],2,'other')):
   with self.assertRaises(ValueError):evaluate(v)
if __name__=='__main__':unittest.main()
