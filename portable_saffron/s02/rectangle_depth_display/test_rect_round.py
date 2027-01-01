import unittest
from rect_round import report
class Test(unittest.TestCase):
 def d(self,k=0):return {'data':{'rectangles':[{'id':'a','x0':'0','x1':'2','y0':'0','y1':'1'},{'id':'b','x0':'1','x1':'3','y0':'0','y1':'1'}]},'digits':k}
 def test_thirds(self):
  r=report(self.d());self.assertEqual([x['display']for x in r['depths']],['0','67','33']);self.assertEqual(r['union_display'],'100');self.assertEqual(r['overlap_display'],'33')
 def test_box_gap(self):
  d={'data':{'rectangles':[{'id':'a','x0':'0','y0':'0','x1':'1','y1':'1'},{'id':'b','x0':'2','y0':'0','x1':'3','y1':'1'}]},'digits':0};r=report(d);self.assertEqual(r['uncovered_display'],'33');self.assertEqual(r['union_display'],'67')
 def test_max(self):
  d={'data':{'rectangles':[{'id':f'r{i}','x0':'0','y0':'0','x1':'1/3','y1':'2/3'}for i in range(32)]},'digits':6};r=report(d);self.assertEqual(len(r['depths']),33);self.assertEqual(r['overlap_display'],'100.000000');self.assertEqual(r['total_units'],100000000)
 def test_refusals(self):
  for k in (7,True,-1):
   with self.assertRaises(ValueError):report(self.d(k))
