import json,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from decimal_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
class Test(unittest.TestCase):
 def test_sample(self):
  d=json.loads(Path('example.json').read_text());s=render(d);r=ET.fromstring(s);g=r.findall('s:g',NS)
  self.assertEqual(len(g),9);self.assertEqual({v.get('data-state') for v in g},{'exact','rounded','absent','null','blank','invalid'})
  self.assertEqual(g[4].findall('s:text',NS)[-1].text,'E');self.assertEqual(g[5].findall('s:text',NS)[-1].text,'R');self.assertTrue(all(x.find('s:title',NS) is not None for x in g))
 def test_bounds(self):
  r=ET.fromstring(render({'positions':[{'value':'0'}]*128,'places':40,'mode':'half_up'}));self.assertEqual(r.get('viewBox'),'0 0 688 860')
  for g in r.findall('s:g',NS):
   rect=g.find('s:rect',NS);self.assertLessEqual(int(rect.get('x'))+80,688);self.assertLessEqual(int(rect.get('y'))+44,860)
 def test_no_active(self):
  s=render({'positions':[{'value':'<script>hello</script>'}],'places':0,'mode':'half_even'});self.assertNotIn('<script',s)
  with self.assertRaises(ValueError):render({'positions':[],'places':2,'mode':'half_even'})
