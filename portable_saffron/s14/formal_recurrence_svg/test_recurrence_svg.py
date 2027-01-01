import json,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from recurrence_svg import svg
NS={'s':'http://www.w3.org/2000/svg'}
def titles(d):return [x.text for x in ET.fromstring(svg(d)).findall('.//s:title',NS)]
class Cards(unittest.TestCase):
    def test_sample(self):
        d=json.loads(Path('example.json').read_text());t=titles(d)
        self.assertIn('Term 4: Exact',t);self.assertIn('Term 3: Undetermined',t);self.assertEqual(t.count('Exact value: 0'),3);self.assertEqual(t.count('Exact value: Unavailable'),5)
        self.assertNotIn('<script',svg(d))
    def test_max(self):
        d=dict(coefficients=['1']+['0']*7,seeds=[{}]*8,terms=32,bias='0',places=2,mode='half_even');self.assertEqual(titles(d).count('Exact value: Unavailable'),32)
    def test_long_and_refusal(self):
        d=dict(coefficients=['999999999999'],seeds=[{'value':'999999999999'}],terms=8,bias='0',places=2,mode='half_even');s=svg(d);t=titles(d);self.assertIn('See exact JSON',s);self.assertTrue(any(len(x)>62 and x.startswith('Exact value: ') for x in t))
        d['terms']=33
        with self.assertRaises(ValueError):svg(d)
