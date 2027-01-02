import unittest,json
from pathlib import Path
from xml.etree import ElementTree as E
from fractions import Fraction
from revision_svg import render
class Tests(unittest.TestCase):
 def test_sample(self):
    a=E.fromstring(render(json.loads(Path('example.json').read_text())));b=[x for x in a.iter() if x.get('data-status')]
    self.assertEqual(len(b),4);self.assertEqual(sum(int(x.get('data-count')) for x in b),4)
    for x in b:self.assertTrue(0<=Fraction(400*int(x.get('data-count')),int(x.get('data-total')))-Fraction(x.get('width'))<Fraction(1,1000))
 def test_empty(self):
    a={'header':['h'],'rows':[]};self.assertIn('Union denominator undefined',render(dict(before=a,after=a)))
if __name__=='__main__':unittest.main()
