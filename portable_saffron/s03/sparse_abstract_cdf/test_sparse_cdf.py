import unittest
from sparse_cdf import evaluate
def run(items):return evaluate(dict(items=items,places=0,mode='half_even'))
class Test(unittest.TestCase):
 def test_sample(self):
  r=run([dict(id='x',point='0',a='1',b='0'),dict(id='y',point='2',a='1',b='1'),dict(id='z',point='5',a='0',b='1'),dict(id='w',point='1',a='7'),dict(id='v',point='3',a=None,b=True)])
  self.assertEqual((r['paired'],r['complete_status'],r['observed_result']['cdf_area']),(3,'unknown','5/2'));self.assertEqual(r['records'][0]['b'],'0')
 def test_missing(self):self.assertIsNone(run([dict(id='a',point='0')])['observed_result'])
 def test_zero(self):self.assertEqual(run([dict(id='a',point='0',a='0',b='1')])['complete_status'],'undefined_zero_total')
 def test_max(self):
  r=run([dict(id=str(i),point=str(i),a='1' if i==0 else '0',b='1' if i==63 else '0') for i in range(64)]);self.assertEqual(r['observed_result']['cdf_area'],'63')
 def test_refusal(self):
  for items in ([],[dict(id='a',point='0'),dict(id='a',point='1')],[dict(id='a',point='1'),dict(id='b',point='1.0')],[dict(id='a',point='bad')]):
   with self.assertRaises(ValueError):run(items)
if __name__=='__main__':unittest.main()
