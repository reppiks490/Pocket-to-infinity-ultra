import json,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from contingency_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
class Test(unittest.TestCase):
 def test_sample(self):
  r=ET.fromstring(render(json.loads(Path('example.json').read_text())));g=r.findall('s:g',NS);self.assertEqual(len(g),9);self.assertEqual({v.get('data-state') for v in g},{'absent','null','blank','invalid','no_reference'})
  self.assertTrue(all(x.find('s:title',NS) is not None for x in g))
 def test_full(self):
  d={'cells':[[{'value':1},{'value':0}],[{'value':0},{'value':1}]],'places':0,'mode':'half_even'}
  r=ET.fromstring(render(d));self.assertEqual({g.get('data-state') for g in r.findall('s:g',NS)},{'above','below'})
  r=ET.fromstring(render(dict(d,cells=[[{'value':999999999999}]*16]*16)));self.assertEqual(r.get('viewBox'),'0 0 700 746');g=r.findall('s:g',NS);self.assertEqual(len(g),256);self.assertEqual({x.get('data-state') for x in g},{'zero'})
  for x in g:
   rect=x.find('s:rect',NS);self.assertLessEqual(int(rect.get('x'))+38,700);self.assertLessEqual(int(rect.get('y'))+38,746)
 def test_refusal(self):
  with self.assertRaises(ValueError):render({'cells':[],'places':0,'mode':'half_even'})
