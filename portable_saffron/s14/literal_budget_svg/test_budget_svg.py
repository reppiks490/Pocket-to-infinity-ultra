import unittest
from xml.etree import ElementTree as E
from fractions import Fraction
from budget_svg import render
class Tests(unittest.TestCase):
 def test_max_sample(self):
    d=dict(header_units=1,row_units=[1900]*512,row_limit=127,unit_limit=250000)
    a=E.fromstring(render(d));bars=[x for x in a.iter() if x.get('data-kind')]
    self.assertEqual(len(bars),10);self.assertEqual([int(x.get('data-count')) for x in bars[::2]],[127,127,127,127,4])
    for x in bars:
        exact=Fraction(360*int(x.get('data-count')),int(x.get('data-limit')))
        self.assertTrue(0<=exact-Fraction(x.get('width'))<Fraction(1,1000))
    self.assertEqual(bars[0].get('width'),'360.000')
 def test_refusal(self):
    with self.assertRaises(ValueError):render(dict(header_units=0,row_units=[1]*21,row_limit=1,unit_limit=1))
if __name__=='__main__':unittest.main()
