import unittest,subprocess,sys
from sparse_count import evaluate
def lbl(x):return dict(display=x,places=0,mode='half_even')
def go(n,ids,rs):return evaluate(dict(denominator=n,declared_ids=ids,records=[dict(id=i,value=v) for i,v in rs]))
class Tests(unittest.TestCase):
 def test_states(self):
  r=go(1000,list('abcde'),[('b',None),('c','   '),('d',False),('e',lbl('0'))])
  self.assertEqual(r['counts'],dict(absent=1,null=1,blank=1,invalid=1,observed=1))
  self.assertEqual(r['observed_minimum_sum'],0);self.assertEqual(r['observed_maximum_sum'],5);self.assertIsNone(r['complete_compatible'])
 def test_no_data(self):
  r=go(100,['a'],[]);self.assertIsNone(r['observed_minimum_sum']);self.assertIsNone(r['complete_partition'])
 def test_impossible_label(self):
  r=go(3,['a','b'],[('a',lbl('50'))]);self.assertEqual(r['impossible_labels'],1);self.assertIsNone(r['observed_minimum_sum']);self.assertIsNone(r['complete_compatible'])
 def test_complete(self):
  self.assertTrue(go(100,['a','b'],[('a',lbl('50')),('b',lbl('50'))])['complete_compatible'])
  self.assertFalse(go(3,['a','b'],[('a',lbl('50')),('b',lbl('50'))])['complete_compatible'])
 def test_max(self):
  ids=[str(i) for i in range(64)];r=go(10**9,ids,[(i,lbl('100' if i=='0' else '0')) for i in ids]);self.assertTrue(r['complete_compatible'])
 def test_refusals(self):
  for ids,rs in [([],[]),(['a','a'],[]),(['a'],[('x',None)]),(['a','b'],[('a',None),('a',None)])]:
   with self.assertRaises(ValueError):go(100,ids,rs)
  p=subprocess.run([sys.executable,'-B','sparse_count.py'],input=b'{"denominator":100,"declared_ids":["a"],"records":[{"id":"a","value":NaN}]}',capture_output=True)
  self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
if __name__=='__main__':unittest.main()
