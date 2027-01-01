import json,unittest
from pathlib import Path
from xml.etree import ElementTree as E
from concentration_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
class Test(unittest.TestCase):
 def test_sample(self):
  r=E.fromstring(render(json.loads(Path(__file__).with_name('example.json').read_text())))
  p=r.find('.//s:polyline',NS);self.assertEqual(p.get('points'),'60,380 160.0,380.0 260.0,305.0 360.0,80.0')
 def test_max(self):
  r=E.fromstring(render(dict(items=[dict(id=str(i),value='0' if i<63 else '1') for i in range(64)],places=0,mode='half_even')))
  pts=r.find('.//s:polyline',NS).get('points').split();self.assertEqual(len(pts),65);self.assertEqual(pts[-2:],[ '355.3125,380.0','360.0,80.0'])
 def test_undefined(self):
  for items in ([dict(id='a',value='0')],[dict(id='a')]):
   r=E.fromstring(render(dict(items=items,places=0,mode='half_even')));self.assertIsNone(r.find('.//s:polyline',NS))
  with self.assertRaises(ValueError):render({})
if __name__=='__main__':unittest.main()
