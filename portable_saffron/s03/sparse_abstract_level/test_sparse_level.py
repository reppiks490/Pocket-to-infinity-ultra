import unittest
from sparse_level import evaluate
def run(items):return evaluate(dict(items=items,target='0',places=2,mode='half_even'))
class Test(unittest.TestCase):
 def test_gap(self):
  r=run([dict(id='a',x='0',y='0'),dict(id='b',x='1'),dict(id='c',x='2',y='0')]);self.assertEqual(r['observed_result']['component_count'],2);self.assertEqual(r['known_edges'],0);self.assertEqual(r['complete_status'],'unknown')
 def test_missing(self):self.assertEqual(run([dict(id='a',x='0')])['observed_status'],'unknown_no_observations')
 def test_plateau(self):self.assertEqual(run([dict(id='a',x='0',y='0'),dict(id='b',x='1',y='0')])['observed_result']['components'],[dict(lower='0',upper='1',kind='interval')])
 def test_max(self):self.assertEqual(run([dict(id=str(i),x=str(i),y=str((-1)**i)) for i in range(64)])['observed_result']['component_count'],63)
 def test_refusal(self):
  for items in ([],[dict(id='a',x='0'),dict(id='a',x='1')],[dict(id='a',x='1'),dict(id='b',x='1.0')],[dict(id='a',x='bad')]):
   with self.assertRaises(ValueError):run(items)
if __name__=='__main__':unittest.main()
