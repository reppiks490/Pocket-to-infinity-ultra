import json,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from tolerance_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
class Test(unittest.TestCase):
 def test_sample(self):
  r=ET.fromstring(render(json.loads(Path('example.json').read_text())));g=r.findall('s:g',NS)
  self.assertEqual(len(g),9);self.assertEqual({v.get('data-state') for v in g},{'pass','fail','apparent_false_pass','apparent_false_fail','unavailable'})
  self.assertEqual(g[5].findall('s:text',NS)[-1].text,'A');self.assertEqual(g[6].findall('s:text',NS)[-1].text,'B');self.assertTrue(all(x.find('s:title',NS) is not None for x in g))
 def test_bounds(self):
  r=ET.fromstring(render({'pairs':[{'reference':'0','candidate':'0'}]*128,'absolute':'0','relative':'0','places':40,'mode':'half_up'}));self.assertEqual(r.get('viewBox'),'0 0 688 876')
  for g in r.findall('s:g',NS):
   rect=g.find('s:rect',NS);self.assertLessEqual(int(rect.get('x'))+80,688);self.assertLessEqual(int(rect.get('y'))+44,876)
 def test_no_active(self):
  s=render({'pairs':[{'reference':'<script>hello</script>'}],'absolute':'0','relative':'0','places':0,'mode':'half_even'});self.assertNotIn('<script',s)
  with self.assertRaises(ValueError):render({'pairs':[],'absolute':'0','relative':'0','places':2,'mode':'half_even'})
