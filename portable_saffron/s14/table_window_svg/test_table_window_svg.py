import json,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from table_window_svg import svg
NS={'s':'http://www.w3.org/2000/svg'}
def titles(d):return [x.text for x in ET.fromstring(svg(d)).findall('.//s:title',NS)]
class Cards(unittest.TestCase):
    def test_sample(self):
        d=json.loads(Path('example.json').read_text());t=titles(d)
        self.assertIn('Window 0: Partial',t);self.assertIn('Window 1: No observations',t);self.assertIn('Window 3: Complete',t)
        self.assertEqual(t.count('Full total: Unavailable'),2);self.assertEqual(t.count('Full total: 0'),1);self.assertNotIn('<script',svg(d))
    def test_max(self):
        d=dict(table=[[{}]*16 for _ in range(16)],windows=[[0,0,16,16]]*32,places=2,mode='half_even');self.assertEqual(titles(d).count('Full total: Unavailable'),32)
    def test_long_refusal(self):
        d=dict(table=[[{'value':f'1/{999999999989-i*2}'} for i in range(16)]],windows=[[0,0,1,16]],places=2,mode='half_even')
        s=svg(d);self.assertIn('See exact JSON',s);self.assertTrue(any(x.startswith('Full total:') and len(x)>62 for x in titles(d)))
        d['windows']=[[0,0,0,1]]
        with self.assertRaises(ValueError):svg(d)
