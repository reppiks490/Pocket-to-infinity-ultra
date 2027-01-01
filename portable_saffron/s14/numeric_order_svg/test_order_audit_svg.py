import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from order_audit_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
class Tests(unittest.TestCase):
 def test_sample(self):
    r=ET.fromstring(render(json.loads(Path('example.json').read_text())));g=r.findall('s:g',NS)
    self.assertEqual(len(g),8);self.assertEqual([x.get('data-class') for x in g],['clear','unknown','inversion','inversion','unknown','unknown','unknown','inversion'])
 def test_max(self):
    r=ET.fromstring(render({'positions':[{'value':str(i)} for i in range(128,0,-1)]}));g=r.findall('s:g',NS)
    self.assertEqual(len(g),128);self.assertEqual(r.get('viewBox'),'0 0 688 380');self.assertEqual(g[-1].get('data-greater'),'127')
 def test_refusal(self):
    with self.assertRaises(ValueError):render({})
