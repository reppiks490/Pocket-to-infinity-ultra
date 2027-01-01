import unittest
from rect_sparse import audit
class Test(unittest.TestCase):
 def test_sparse(self):
  d={'rectangles':[dict(id='a',x0='0',y0='0',x1='1',y1='1'),dict(id='b',x0='2',y0=None,x1='3')]};r=audit(d);self.assertEqual(r['valid_fraction'],'1/2');self.assertIsNone(r['full']);self.assertEqual(r['known']['union_area'],'1');self.assertEqual(r['rows'][1]['fields']['y0']['state'],'null');self.assertEqual(r['rows'][1]['fields']['y1']['state'],'absent')
 def test_invalid(self):
  d={'rectangles':[dict(id='a',x0='0',y0='0',x1='0',y1='1'),dict(id='b',x0=True,y0=' ',x1='💡',y1='1')]};r=audit(d);self.assertEqual(r['rows'][0]['status'],'invalid_extent');self.assertEqual(r['rows'][1]['fields']['x0']['state'],'invalid');self.assertEqual(r['rows'][1]['fields']['y0']['state'],'blank');self.assertIsNone(r['known'])
 def test_complete(self):
  d={'rectangles':[dict(id=f'r{i}',x0='0',y0='0',x1='1/3',y1='1')for i in range(32)]};r=audit(d);self.assertEqual(r['valid'],32);self.assertEqual(r['known'],r['full']);self.assertEqual(r['full']['union_area'],'1/3')
 def test_refusals(self):
  for d in ({'rectangles':[{'id':'a'},{'id':'a'}]},{'rectangles':[{'id':f'r{i}'}for i in range(33)]},{'rectangles':[{'id':'a','extra':'1'}]}):
   with self.assertRaises(ValueError):audit(d)
