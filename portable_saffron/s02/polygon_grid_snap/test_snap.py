import unittest
from polygon_snap import snap
def req(coords,step='1',mode='half_even'):return dict(polygon=dict(points=[dict(x=str(x),y=str(y)) for x,y in coords]),step=step,origin=dict(x='0',y='0'),mode=mode)
class Test(unittest.TestCase):
 def test_change(self):
  a=req([('0.1','0.1'),('2.1','0.1'),('2.1','2.1'),('0.1','2.1')]);r=snap(a)
  self.assertEqual(r['status'],'valid');self.assertEqual(r['area_change_exact'],'0');self.assertEqual(r['max_squared_shift_exact'],'1/50')
 def test_collapse(self):
  a=req([('0.1','0.1'),('0.2','0.1'),('0.2','0.2'),('0.1','0.2')]);r=snap(a);self.assertEqual(r['status'],'invalid_snapped');self.assertIsNone(r['snapped_measurement']);self.assertEqual(r['original_measurement']['area_exact'],'1/100')
 def test_ties(self):
  a=req([('-0.5','-0.5'),('2.5','-0.5'),('2.5','2.5'),('-0.5','2.5')]);r=snap(a);self.assertEqual(r['snapped_points'][0],{'x':'0','y':'0'})
  a['mode']='half_up';r=snap(a);self.assertEqual(r['snapped_points'][0],{'x':'-1','y':'-1'})
 def test_refuse(self):
  a=req([(0,0),(1,0),(1,1)])
  for k,v in [('step','0'),('step','-1'),('mode','nearest'),('origin',{})]:
   with self.assertRaises(ValueError):snap(dict(a,**{k:v}))
if __name__=='__main__':unittest.main()
