import unittest
from fit_coverage import audit
def d(rows):return dict(rows=rows,tolerance='0')
def row(x,y,role='fit'):return dict(x=x,y=y,role=role)
class Test(unittest.TestCase):
 def test_sparse(self):
  r=audit(d([row('0','0'),row('1','2'),row(None,'20'),row('2','4','check'),row('9','NaN','check')]));self.assertEqual(r['status'],'available_on_complete_pairs');self.assertEqual(r['coverage']['fit']['complete_pairs'],2);self.assertEqual(r['coverage']['check']['declared'],2);self.assertEqual(r['fit']['slope'],'2');self.assertEqual([x['index'] for x in r['fit']['rows']],[0,1,3]);self.assertEqual(r['rows'][2]['x']['state'],'null')
 def test_no_fit(self):
  for rs,reason in [([row('0','1'),row(None,'1')],'insufficient complete fit pairs'),([row('0','1'),row('0','2')],'constant complete fit x')]:
   r=audit(d(rs));self.assertIsNone(r['fit']);self.assertEqual(r['reason'],reason)
 def test_states(self):
  r=audit(d([dict(role='fit'),row('',False),row('0','0','check')]));self.assertEqual(r['rows'][0]['x']['state'],'absent');self.assertEqual(r['rows'][1]['x']['state'],'blank');self.assertEqual(r['rows'][1]['y']['state'],'invalid');self.assertEqual(r['rows'][2]['x']['exact'],'0');self.assertIsNone(r['fit'])
 def test_refusal(self):
  for rs in [[{}],[dict(role='bad')],[dict(role='fit',z='1')]]:
   with self.assertRaises(ValueError):audit(d(rs))
if __name__=='__main__':unittest.main()
