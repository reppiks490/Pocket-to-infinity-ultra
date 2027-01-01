import unittest
from polygon_coverage import audit
class Test(unittest.TestCase):
 def test_incomplete(self):
  p=[dict(x='0',y='0'),dict(x='1',y=None),dict(x='1'),dict(x=' ',y=False)]
  r=audit(dict(points=p));self.assertEqual(r['status'],'incomplete');self.assertEqual(r['coordinate_coverage'],'1/2');self.assertEqual(r['vertex_coverage'],'1/4');self.assertIsNone(r['measurement']);self.assertEqual(r['vertices'][2]['y_state'],'absent')
 def test_complete(self):
  r=audit(dict(points=[dict(x='0',y='0'),dict(x='2',y='0'),dict(x='0',y='2')]));self.assertEqual(r['status'],'valid');self.assertEqual(r['measurement']['area_exact'],'2')
  r=audit(dict(points=[dict(x='0',y='0'),dict(x='1',y='1'),dict(x='0',y='1'),dict(x='1',y='0')]));self.assertEqual(r['status'],'invalid_geometry');self.assertIsNone(r['measurement'])
 def test_refuse(self):
  for p in [[dict(x='0')],[dict(x=[]),{},{}],[dict(z='2'),{},{}]]:
   with self.assertRaises(ValueError):audit(dict(points=p))
if __name__=='__main__':unittest.main()
