import unittest
from poly_interp import interpolate
class Poly(unittest.TestCase):
 def test_quadratic(self):
  d={'points':[{'x':'2','y':'4'},{'x':'0','y':'0'},{'x':'1','y':'1'}],'queries':['1/2','2','3']}
  r=interpolate(d);self.assertEqual(r['coefficients'],['0','1','1']);self.assertEqual(r['degree'],2);self.assertEqual([x['y'] for x in r['queries']],['1/4','4',None])
 def test_offset(self):
  d={'points':[{'x':str(10**18+i),'y':str(i*i)} for i in range(3)],'queries':[str(10**18+1)]}
  r=interpolate(d);self.assertTrue(r['float_x_collision']);self.assertEqual(r['queries'][0]['y'],'1')
 def test_max(self):
  d={'points':[{'x':str(x),'y':str(x**11)} for x in range(12)],'queries':['1/2']*64}
  r=interpolate(d);self.assertEqual(r['degree'],11);self.assertTrue(all(q['y']=='1/2048' for q in r['queries']))
 def test_constant(self):
  r=interpolate({'points':[{'x':'-1/3','y':'4/7'},{'x':'1/3','y':'4/7'}],'queries':['0']});self.assertEqual(r['degree'],0);self.assertEqual(r['queries'][0]['y'],'4/7')
 def test_refusals(self):
  d={'points':[{'x':'0','y':'1'},{'x':'1','y':'2'}],'queries':[]}
  for a in ({**d,'points':[{'x':'0','y':'0'},{'x':'0/1','y':'1'}]},{**d,'points':[{'x':'0','y':'1/0'},{'x':'2','y':'1'}]},{**d,'queries':['0']*65},{**d,'points':[{'x':str(i),'y':'1'} for i in range(13)]},{**d,'queries':[1]}):
   with self.assertRaises(ValueError):interpolate(a)
