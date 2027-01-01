import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from run_length_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
class Tests(unittest.TestCase):
 def test_sample(self):
    r=ET.fromstring(render(json.loads(Path('example.json').read_text())));g=r.findall('s:g',NS)
    self.assertEqual(len(g),9);self.assertEqual([x.get('data-run') for x in g],['0','','1','1','2','','','','3'])
    self.assertEqual([x.get('data-state') for x in g],['observed','absent','observed','observed','observed','null','blank','invalid','observed'])
 def test_max(self):
    r=ET.fromstring(render({'positions':[{'value':str(i%2)} for i in range(256)]}));g=r.findall('s:g',NS)
    self.assertEqual(len(g),256);self.assertEqual(r.get('viewBox'),'0 0 688 700');self.assertEqual(g[-1].get('data-run'),'255')
 def test_refusal(self):
    with self.assertRaises(ValueError):render({})
