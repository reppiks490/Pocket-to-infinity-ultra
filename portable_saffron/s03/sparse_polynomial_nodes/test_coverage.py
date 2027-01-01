import unittest
from poly_coverage import audit
class Test(unittest.TestCase):
 def test_sparse(self):
  a=audit({'points':[{'x':'0','y':'0'},{'x':'1','y':None},{'x':'2','y':'4'},{}],'queries':['1','3']})
  self.assertEqual(a['coverage']['complete_fraction'],'1/2');self.assertIsNone(a['full']);self.assertEqual(a['known']['queries'][0]['y'],'2');self.assertIsNone(a['known']['queries'][1]['y'])
  self.assertEqual(a['rows'][1]['y']['state'],'null');self.assertEqual(a['rows'][3]['x']['state'],'absent')
 def test_types(self):
  a=audit({'points':[{'x':'-0','y':'0'},{'x':'1','y':True},{'x':'2','y':' '},{'x':'3','y':'💡'}],'queries':['0']})
  self.assertEqual([r['y']['state']for r in a['rows']],['observed','invalid','blank','invalid']);self.assertIsNone(a['known']);self.assertEqual(a['status'],'insufficient_complete_nodes')
 def test_duplicate(self):
  a=audit({'points':[{'x':'0','y':'1'},{'x':'0/1'},{'x':'1','y':'2'}],'queries':['0']})
  self.assertEqual(a['status'],'invalid_duplicate_x');self.assertIsNone(a['known'])
 def test_complete_and_refusals(self):
  d={'points':[{'x':str(i),'y':str(i*i)} for i in range(12)],'queries':['1/2']*64}
  a=audit(d);self.assertEqual(a['known'],a['full']);self.assertEqual(a['coverage']['complete_fraction'],'1')
  for bad in ({**d,'points':[{}]*13},{**d,'queries':['x']},{**d,'points':[{'z':'1'},{}]}):
   with self.assertRaises(ValueError):audit(bad)
