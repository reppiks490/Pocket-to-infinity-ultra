import unittest
from xml.etree import ElementTree as ET
from geometry import svg
N={'s':'http://www.w3.org/2000/svg'}
def d(rows):return dict(rows=rows,base=10,max_digits=5,places=2,mode='half_even')
class Test(unittest.TestCase):
 def test_status(self):
  a=d([{'id':'a','value':'0'},{'id':'b','value':'1/6'},{'id':'c','value':'1/7'},{'id':'d'},{'id':'e','value':None},{'id':'f','value':' '},{'id':'g','value':False}]);r=ET.fromstring(svg(a));g=r.findall('s:g',N);self.assertEqual([z.get('data-code')for z in g],list('TRPANBI'))
 def test_max(self):
  r=ET.fromstring(svg(d([{'id':str(i),'value':'1/7'}for i in range(64)])));g=r.findall('s:g',N);self.assertEqual(len(g),64)
  for i,z in enumerate(g):
   rect=z.find('s:rect',N);self.assertEqual((rect.get('x'),rect.get('y'),rect.get('width'),rect.get('height')),(str(16+76*(i%8)),str(36+42*(i//8)),'68','32'));self.assertEqual(z.get('data-code'),'P')
 def test_missing(self):
  r=svg(d([{'id':'a'}]));self.assertIn('Known 0 of 1',r);self.assertIn('data-code="A"',r)
