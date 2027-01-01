import unittest
from polygon import measure
def req(coords):return dict(points=[dict(x=str(x),y=str(y)) for x,y in coords])
class Test(unittest.TestCase):
 def test_rectangle(self):
  a=req([(0,0),(4,0),(4,3),(0,3)]);r=measure(a);self.assertEqual(r['area_exact'],'12');self.assertEqual(r['centroid'],{'x':'2','y':'3/2'});self.assertEqual(r['orientation'],'counterclockwise')
  a['points'].reverse();r=measure(a);self.assertEqual(r['signed_area_exact'],'-12');self.assertEqual(r['centroid'],{'x':'2','y':'3/2'})
 def test_offset(self):
  v=10**18;r=measure(req([(v,v),(v+4,v),(v+4,v+3),(v,v+3)]));self.assertEqual(r['area_exact'],'12');self.assertEqual(r['float_naive_signed_area'],0.0);self.assertNotEqual(r['float_naive_error_exact'],'0')
 def test_concave(self):
  r=measure(req([(0,0),(3,0),(3,1),(1,1),(1,3),(0,3)]));self.assertEqual(r['area_exact'],'5');self.assertEqual(r['centroid'],{'x':'11/10','y':'11/10'})
 def test_refuse(self):
  for pts in [[(0,0),(1,1),(0,1),(1,0)],[(0,0),(1,0),(2,0)],[(0,0),(2,0),(1,0),(1,1)],[(0,0),(1,0),(1,1),(0,0)],[(0,0),(1,0)]]:
   with self.assertRaises(ValueError):measure(req(pts))
if __name__=='__main__':unittest.main()
