import json,unittest
from pathlib import Path
from xml.etree import ElementTree as E
from cdf_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
class Test(unittest.TestCase):
 def test_sample(self):
  r=E.fromstring(render(json.loads(Path(__file__).with_name('example.json').read_text())));a,b=r.findall('.//s:polyline',NS)
  self.assertEqual(a.get('points'),'60,390 60.0,390.0 60.0,240.0 180.0,240.0 180.0,90.0 360.0,90.0 360.0,90.0')
  self.assertEqual(b.get('stroke-dasharray'),'6 4')
 def test_max(self):
  o=dict(items=[dict(id=str(i),point=str(10**22+i),a='1' if i==0 else '0',b='1' if i==63 else '0') for i in range(64)],places=0,mode='half_even');r=E.fromstring(render(o))
  self.assertEqual([len(x.get('points').split()) for x in r.findall('.//s:polyline',NS)],[129,129])
 def test_undefined(self):
  for a,b in [('0','1'),('1','1')]:
   r=E.fromstring(render(dict(items=[dict(id='a',point='0',a=a,b=b)],places=0,mode='half_even')));self.assertEqual(r.findall('.//s:polyline',NS),[])
  with self.assertRaises(ValueError):render({})
if __name__=='__main__':unittest.main()
