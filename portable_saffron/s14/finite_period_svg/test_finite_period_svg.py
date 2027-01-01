import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from finite_period_svg import render
from sparse_finite_period import sparse
NS={'s':'http://www.w3.org/2000/svg'}
class Tests(unittest.TestCase):
 def test_sample(self):
    a=json.loads(Path('example.json').read_text());r=ET.fromstring(render(a));g=r.findall('s:g',NS)
    self.assertEqual(len(g),6);self.assertEqual([x.get('data-state') for x in g],[x['status'] for x in sparse(a)['candidates']])
    self.assertEqual(g[1].get('data-state'),'disproven');self.assertIn('conflicts 1', ''.join(g[1].itertext()))
 def test_max(self):
    r=ET.fromstring(render({'positions':[{'value':'0'}]*128,'periods':list(range(1,65))}));g=r.findall('s:g',NS)
    self.assertEqual(len(g),64);self.assertEqual(r.get('viewBox'),'0 0 688 460');self.assertTrue(all(x.get('data-state')=='verified' for x in g))
 def test_refusal(self):
    with self.assertRaises(ValueError):render({})
