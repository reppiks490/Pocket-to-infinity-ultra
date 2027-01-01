import unittest
from sparse_concentration import evaluate
def run(items):return evaluate(dict(items=items,places=2,mode='half_even'))
class Test(unittest.TestCase):
 def test_example(self):
  r=run([dict(id='a',value='0'),dict(id='b',value='1'),dict(id='c',value='3'),dict(id='d'),dict(id='e',value=None),dict(id='f',value=' '),dict(id='g',value=True)])
  self.assertEqual((r['observed'],r['observed_result']['gini'],r['complete_status']),(3,'1/2','unknown'));self.assertEqual(r['records'][0]['value'],'0')
 def test_missing(self):self.assertIsNone(run([dict(id='a')])['observed_result'])
 def test_zero(self):self.assertEqual(run([dict(id='a',value='0')])['complete_status'],'undefined_zero_total')
 def test_max(self):self.assertEqual(run([dict(id=str(i),value='0' if i<63 else '1') for i in range(64)])['observed_result']['gini'],'63/64')
 def test_refusal(self):
  for items in ([],[dict(id='a'),dict(id='a')],[dict(id='a',bad=1)]):
   with self.assertRaises(ValueError):run(items)
if __name__=='__main__':unittest.main()
