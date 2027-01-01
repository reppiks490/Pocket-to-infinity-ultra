import unittest,subprocess,sys
from sparse_weighted import evaluate
def row(a,b,c,d):return dict(value_low=str(a),value_high=str(b),weight_low=str(c),weight_high=str(d))
def go(ids,rs):return evaluate(dict(declared_ids=ids,records=[dict(id=i,value=v) for i,v in rs],places=2,mode='half_even'))
class Tests(unittest.TestCase):
 def test_states(self):
  r=go(list('abcde'),[('b',None),('c','  '),('d',False),('e',row(0,1,0,0))])
  self.assertEqual(r['counts'],dict(absent=1,null=1,blank=1,invalid=1,observed=1));self.assertIsNone(r['observed_range']['minimum']);self.assertEqual(r['complete_status'],'unknown')
 def test_no_data(self):self.assertIsNone(go(['a'],[])['observed_range'])
 def test_partial(self):
  r=go(['a','b'],[('a',row(0,1,0,1))]);self.assertEqual(r['observed_range']['maximum'],'1');self.assertIsNone(r['complete_range']);self.assertTrue(r['observed_range']['zero_total_possible'])
 def test_complete(self):
  self.assertEqual(go(['a'],[('a',row(1,2,0,0))])['complete_status'],'undefined')
  self.assertEqual(go(['a'],[('a',row(1,2,1,1))])['complete_status'],'defined')
 def test_max(self):
  ids=[str(i) for i in range(64)];r=go(ids,[(i,row(0,1,1,1)) for i in ids]);self.assertEqual(r['observed_range']['maximum'],'1')
 def test_refusals(self):
  for ids,rs in [([],[]),(['a','a'],[]),(['a'],[('x',None)]),(['a','b'],[('a',None),('a',None)])]:
   with self.assertRaises(ValueError):go(ids,rs)
  p=subprocess.run([sys.executable,'-B','sparse_weighted.py'],input=b'{"places":2,"mode":"half_even","declared_ids":["a"],"records":[{"id":"a","value":NaN}]}',capture_output=True);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
if __name__=='__main__':unittest.main()
