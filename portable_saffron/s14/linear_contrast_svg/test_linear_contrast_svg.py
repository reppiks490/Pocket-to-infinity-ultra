import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from linear_contrast_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
class Tests(unittest.TestCase):
 def test_sample(self):
    a=json.loads(Path('example.json').read_text());r=ET.fromstring(render(a))
    cards=r.findall('s:g',NS);self.assertEqual(len(cards),3)
    self.assertEqual([c.get('data-complete') for c in cards],['true','false','true'])
    self.assertIn('Full: unavailable', ''.join(cards[1].itertext()))
    self.assertIn('Full: 0', ''.join(cards[2].itertext()))
 def test_max(self):
    ids=['R'+str(i) for i in range(32)];a=dict(rows=[dict(id=i) for i in ids],contrasts=[dict(id='C'+str(i),weights=dict.fromkeys(ids,'0')) for i in range(16)],places=2,mode='half_even')
    r=ET.fromstring(render(a));self.assertEqual(len(r.findall('s:g',NS)),16);self.assertEqual(r.get('viewBox'),'0 0 720 1004')
 def test_refusal(self):
    with self.assertRaises(ValueError):render({})
