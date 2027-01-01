import unittest
from sparse_diff import evaluate
def cfg(items,k=2):return {'items':items,'order':k,'places':0,'mode':'half_even'}
class Tests(unittest.TestCase):
 def test_gap(self):
  r=evaluate(cfg([{'id':'a','value':'0'},{'id':'b','value':'1'},{'id':'c'},{'id':'d','value':'3'},{'id':'e','value':'3'}]))
  self.assertEqual([x['known'] for x in r['levels']],[4,2,0]);self.assertEqual([x['exact'] for x in r['levels'][1]['cells']],['1',None,None,'0']);self.assertTrue(all(x['different_display'] is None for x in r['levels'][2]['cells']))
 def test_rounding(self):
  r=evaluate(cfg([{'id':str(i),'value':v} for i,v in enumerate(['0.49','0.51','0.49'])]));self.assertEqual(r['levels'][2]['cells'][0]['early_minus_exact'],'-49/25');self.assertEqual(r['levels'][1]['different_display_count'],2)
 def test_mixed(self):
  r=evaluate(cfg([{'id':'a','value':None},{'id':'b','value':' '},{'id':'c','value':True},{'id':'d','value':'0'},{'id':'e'}]))
  self.assertEqual(r['states'],{'absent':1,'null':1,'blank':1,'invalid':1,'observed':1});self.assertEqual(r['records'][0]['raw_json'],'null');self.assertIsNone(r['records'][-1]['raw_json']);self.assertEqual(r['levels'][0]['cells'][3]['exact'],'0')
 def test_max(self):
  r=evaluate(cfg([{'id':str(i),'value':str(i)} for i in range(64)],8));self.assertEqual(r['known_cells'],540);self.assertEqual(r['levels'][8]['known'],56);self.assertEqual(r['levels'][8]['cells'][-1]['end_id'],'63')
 def test_refusal(self):
  good=cfg([{'id':'a'},{'id':'b'},{'id':'c'}])
  for v in ({**good,'items':[{'id':'a'}]*3},{**good,'items':[{'id':'a','other':0},{'id':'b'}]},{**good,'order':3},{**good,'places':33},{**good,'mode':'floor'}):
   with self.assertRaises(ValueError):evaluate(v)
if __name__=='__main__':unittest.main()
