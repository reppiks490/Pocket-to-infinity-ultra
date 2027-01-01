import json,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from rank_agreement_svg import svg
NS={'s':'http://www.w3.org/2000/svg'}
def d(pairs):return dict(pairs=pairs,places=3,mode='half_even')
def circles(x):return ET.fromstring(svg(x)).findall('.//s:circle',NS)
class Plot(unittest.TestCase):
    def test_sample(self):
        x=json.loads(Path('example.json').read_text());c=circles(x);self.assertEqual(len(c),3)
        self.assertEqual((c[0].get('cx'),c[0].get('cy')),('109','518'));self.assertIn('source indices [0]',c[0].findtext('s:title',namespaces=NS))
        self.assertIn('Full coefficient: Unavailable',svg(x))
    def test_coincident(self):
        c=circles(d([{'x':'1','y':'1'}]*3));self.assertEqual(len(c),1);self.assertIn('count 3',c[0].findtext('s:title',namespaces=NS))
    def test_max_and_empty(self):
        c=circles(d([{'x':str(i),'y':str(i)} for i in range(64)]));self.assertEqual(len(c),64);self.assertEqual((c[-1].get('cx'),c[-1].get('cy')),('484','140'))
        self.assertEqual(circles(d([{}])),[]);self.assertIn('No complete pairs',svg(d([{}])))
        with self.assertRaises(ValueError):svg(d([]))
