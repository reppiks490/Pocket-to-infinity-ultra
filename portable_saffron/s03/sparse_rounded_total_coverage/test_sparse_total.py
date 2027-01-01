import unittest,subprocess,sys
from sparse_total import evaluate
def lbl(x):return dict(display=x,places=0,mode='half_even')
def row(i,v):return dict(id=i,value=v)
def go(ids,records,total='0'):return evaluate(dict(declared_ids=ids,records=records,total=lbl(total)))
class Tests(unittest.TestCase):
 def test_states(self):
  r=go(list('abcde'),[row('b',None),row('c','  '),row('d',False),row('e',lbl('0'))])
  self.assertEqual(r['counts'],dict(absent=1,null=1,blank=1,invalid=1,observed=1))
  self.assertIsNone(r['complete_compatible']);self.assertIsNotNone(r['observed_total'])
 def test_no_observations(self):
  r=go(['a'],[]);self.assertIsNone(r['observed_total']);self.assertIsNone(r['complete_compatible'])
 def test_exact_complete(self):
  self.assertTrue(go(['a','b'],[row('a',lbl('0')),row('b',lbl('0'))])['complete_compatible'])
  self.assertFalse(go(['a'],[row('a',lbl('0'))],'10')['complete_compatible'])
 def test_maximum(self):
  ids=[str(i) for i in range(64)];r=go(ids,[row(i,lbl('0')) for i in ids])
  self.assertTrue(r['complete']);self.assertEqual(r['observed'],64)
 def test_nonfinite_cli(self):
  r=subprocess.run([sys.executable,'-B','sparse_total.py'],input=b'{"declared_ids":["a"],"records":[{"id":"a","value":NaN}],"total":{"display":"0","places":0,"mode":"half_even"}}',capture_output=True)
  self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
 def test_invalid_schema(self):
  for ids,rs in [(['a','a'],[]),(['a'],[row('z',None)]),(['a','b'],[row('a',None),row('a',None)]),([],[]),(['a'],[row([],0)])]:
   with self.subTest(ids=ids,rs=rs),self.assertRaises(ValueError):go(ids,rs)
if __name__=='__main__':unittest.main()
