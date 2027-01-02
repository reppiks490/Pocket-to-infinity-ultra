import unittest,json
from pathlib import Path
from fractions import Fraction
from xml.etree import ElementTree as E
from slot_svg import render
class Tests(unittest.TestCase):
 def test_sparse(self):
    a=E.fromstring(render(json.loads(Path('example.json').read_text())));bars=[r for r in a.iter() if r.get('data-state')]
    self.assertEqual(len(bars),6);self.assertEqual(sum(int(r.get('data-count')) for r in bars),6)
    for r in bars:self.assertTrue(0<=Fraction(400*int(r.get('data-count')),int(r.get('data-total')))-Fraction(r.get('width'))<Fraction(1,1000))
 def test_all_missing(self):
    d=json.loads(Path('example.json').read_text());d['slots']=[{}]*6
    a=render(d);self.assertIn('Matched numeric rows: 0 / 6',a);self.assertIn('Full canonical match: no',a)
if __name__=='__main__':unittest.main()
