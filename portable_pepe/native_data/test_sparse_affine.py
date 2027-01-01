import unittest
from sparse_affine import evaluate
def obj(items):return {'matrix':[['1','0','0'],['0','1','0']],'items':items,'places':0,'mode':'half_even'}
class Tests(unittest.TestCase):
 def test_mixed(self):
  r=evaluate(obj([{'id':'a','x':'0','y':'0'},{'id':'b','x':'1/10','y':'0'},{'id':'c','x':'0'},{'id':'d','x':None,'y':' '},{'id':'e','x':True,'y':'0'}]))
  self.assertEqual(r['complete'],2);self.assertEqual(r['coordinate_states']['x'],{'absent':0,'null':1,'blank':0,'invalid':1,'observed':3});self.assertEqual(r['display_collisions'],[{'display':['0','0'],'ids':['a','b']}]);self.assertIsNone(r['records'][2]['transformed']);self.assertEqual(r['records'][0]['transformed'],['0','0'])
 def test_empty_complete_singular(self):
  o=obj([{'id':'a'},{'id':'b','x':'1','y':None}]);o['matrix']=[['0','0','3'],['0','0','1']]
  r=evaluate(o);self.assertEqual(r['complete'],0);self.assertIsNone(r['inverse']);self.assertEqual(r['display_collisions'],[]);self.assertTrue(all(x['transformed'] is None for x in r['records']))
 def test_max(self):
  r=evaluate(obj([{'id':str(i),'x':str(i)+'/100','y':'0'} for i in range(64)]));self.assertEqual(r['complete'],64);self.assertEqual(sum(len(x['ids']) for x in r['display_collisions']),64);self.assertEqual(r['distinct_exact_points'],64)
 def test_normalized_decimal(self):
  source='0.'+'1'*98
  r=evaluate(obj([{'id':'a','x':source,'y':'0'}]));self.assertEqual(r['complete'],1);self.assertGreater(len(r['records'][0]['x']),100);self.assertEqual(r['records'][0]['transformed'][0],r['records'][0]['x'])
 def test_refusal(self):
  for o in [obj([]),obj([{'id':'a'}]*2),obj([{'id':'x','foo':'0'}]),obj([{'id':'x y'}]),{**obj([{'id':'x'}]),'mode':'floor'}]:
   with self.assertRaises(ValueError):evaluate(o)
if __name__=='__main__':unittest.main()
