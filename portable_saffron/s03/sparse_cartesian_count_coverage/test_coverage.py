import unittest
from count_coverage import audit
def d(a,b):return dict(left=a,right=b)
def row(v,c):return dict(value=v,count=c)
class Test(unittest.TestCase):
 def test_partial(self):
  r=audit(d([row('0','2'),row('1',None),row('2','0')],[row('0','3')]));self.assertEqual(r['full_status'],'unknown_incomplete');self.assertEqual(r['known']['total'],'6');self.assertIsNone(r['full']);self.assertEqual(r['coverage']['left']['complete_fraction'],'2/3');self.assertEqual(r['rows']['left'][2]['count']['exact'],'0')
 def test_duplicate(self):
  r=audit(d([row('0','1'),row('0',None)],[row('0','1')]));self.assertEqual(r['full_status'],'invalid_duplicate_value');self.assertIsNone(r['known'])
 def test_complete(self):
  r=audit(d([row('0','1')],[row('2','3')]));self.assertEqual(r['full_status'],'complete');self.assertEqual(r['full']['total'],'3')
 def test_states_zero(self):
  r=audit(d([{},row('','0'),row(False,None)],[row('0','1')]));self.assertEqual(r['rows']['left'][0]['value']['state'],'absent');self.assertEqual(r['rows']['left'][1]['value']['state'],'blank');self.assertEqual(r['rows']['left'][2]['value']['state'],'invalid');self.assertIsNone(r['known'])
  r=audit(d([row('0','0')],[row('1','1')]));self.assertEqual(r['full_status'],'invalid_zero_total')
  for a in [d([],[]),d([{'x':'1'}],[{}]),d([{}]*33,[{}])]:
   with self.assertRaises(ValueError):audit(a)
if __name__=='__main__':unittest.main()
