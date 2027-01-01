import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from rebin_svg import svg
NS={'s':'http://www.w3.org/2000/svg'}
def texts(d):return [x.text for x in ET.fromstring(svg(d)).findall('.//s:title',NS)]
class Cards(unittest.TestCase):
    def test_sample(self):
        d=json.loads(Path('example.json').read_text());s=svg(d);t=texts(d)
        self.assertEqual(t.count('Status: Unbounded'),2);self.assertEqual(t.count('Status: Exact'),1)
        self.assertIn('Full upper: Unbounded',t);self.assertEqual(t.count('Full upper: 0'),1)
        self.assertNotIn('<script',s)
    def test_finite(self):
        d=dict(source_edges=['0','2'],target_edges=['0','1','2'],mass=[{'value':'3'}],places=2,mode='half_even')
        t=texts(d);self.assertEqual(t.count('Status: Finite range'),2);self.assertEqual(t.count('Full upper: 3'),2)
    def test_max_and_refusal(self):
        d=dict(source_edges=['0','32'],target_edges=list(map(str,range(33))),mass=[{'value':'1'}],places=2,mode='half_even')
        self.assertEqual(texts(d).count('Status: Finite range'),32)
        d['target_edges'][-1]='31'
        with self.assertRaises(ValueError):svg(d)
