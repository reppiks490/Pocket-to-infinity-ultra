import unittest
from rectangle_coverage import measure
def box(i,x0,y0,x1,y1):return dict(id=i,x0=str(x0),y0=str(y0),x1=str(x1),y1=str(y1))
class Test(unittest.TestCase):
 def test_overlap(self):
  a=measure({'rectangles':[box('a',0,0,2,2),box('b',1,1,3,3)]});self.assertEqual((a['union_area'],a['overlap_area'],a['sum_area'],a['uncovered_box_area']),('7','1','8','2'))
 def test_touch(self):
  a=measure({'rectangles':[box('a',0,0,1,1),box('b',1,0,2,1)]});self.assertEqual(a['overlap_area'],'0');self.assertEqual(a['union_area'],'2')
 def test_large(self):
  x=10**18;a=measure({'rectangles':[box('a',x,x,x+1,x+1)]});self.assertEqual(a['union_area'],'1');self.assertTrue(a['float_endpoint_collision'])
 def test_max(self):
  a=measure({'rectangles':[box(f'r{i}',0,0,'1/3','2/3')for i in range(32)]});self.assertEqual(a['max_depth'],32);self.assertEqual(a['union_area'],'2/9');self.assertEqual(a['sum_area'],'64/9')
 def test_refusals(self):
  for a in ([box('a',0,0,0,1)],[box('a',1,0,0,1)],[box('a',0,0,1,1)]*2,[box(f'r{i}',0,0,1,1)for i in range(33)],[box('a','1/0',0,1,1)]):
   with self.assertRaises(ValueError):measure({'rectangles':a})
