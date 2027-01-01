import unittest
from system_coverage import audit
def d(rows,n=2):return dict(columns=n,equations=rows)
def row(co,rhs):return dict(coefficients=co,rhs=rhs)
class Test(unittest.TestCase):
 def test_partial(self):
  r=audit(d([row({'0':'1','1':'0'},'2'),row({'1':'1'},'3')]));self.assertEqual(r['full_status'],'unknown_incomplete');self.assertEqual(r['observed']['status'],'underdetermined');self.assertEqual(r['complete_indices'],[0]);self.assertEqual(r['rows'][1]['cells'][0]['state'],'absent')
 def test_contradiction(self):
  r=audit(d([row({'0':'1'},'1'),row({'0':'1'},'2'),row({},None)],1));self.assertEqual(r['full_status'],'inconsistent_by_observed_subset');self.assertEqual(r['observed']['contradiction']['rhs'],'1')
 def test_complete(self):
  r=audit(d([row({'0':'1','1':'0'},'2'),row({'0':'0','1':'1'},'3')]));self.assertEqual(r['full_status'],'unique');self.assertEqual(r['observed']['particular'],['2','3'])
 def test_types(self):
  r=audit(d([row({'0':False,'1':''},None),dict(coefficients={})]));self.assertEqual(r['observed'],None);self.assertEqual(r['rows'][0]['cells'][0]['state'],'invalid');self.assertEqual(r['rows'][0]['cells'][1]['state'],'blank');self.assertEqual(r['rows'][1]['rhs']['state'],'absent')
  for a in [d([row({'2':'1'},'0')]),d([{}]),d([],1)]:
   with self.assertRaises(ValueError):audit(a)
if __name__=='__main__':unittest.main()
