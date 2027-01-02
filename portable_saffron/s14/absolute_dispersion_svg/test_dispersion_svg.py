import unittest,json
from pathlib import Path
from fractions import Fraction as F
from xml.etree import ElementTree as E
from dispersion_svg import render,METRICS
from sparse_dispersion import sparse
NS={'s':'http://www.w3.org/2000/svg'}
class Test(unittest.TestCase):
 def check(self,d):
  a=render(d);self.assertEqual(a,render(d));r=E.fromstring(a);o=sparse(d)['observed_subset'];series=[o,o['counterfactual_round_first'] if o else None];mx=max((F(v[k]) for v in series if v for k in METRICS),default=F(0));gs=r.findall('.//s:g/s:g',NS);self.assertEqual(len(gs),8)
  for g in gs:
   src=series[int(g.get('data-series'))];v=src[g.get('data-metric')] if src else None;rs=g.findall('s:rect',NS);w=int(F(v)*468/mx) if v is not None and mx else 0;self.assertEqual(len(rs),2 if w else 1)
   if w:self.assertEqual(int(rs[1].get('width')),w)
   self.assertTrue(g.findtext('s:title',namespaces=NS).endswith(': '+(v if v is not None else 'Unavailable')))
   for x in rs:self.assertTrue(int(x.get('x'))+int(x.get('width'))<=660 and int(x.get('y'))+int(x.get('height'))<=485)
  self.assertFalse(r.findall('.//s:script',NS));return a
 def test_sample(self):self.assertIn('Full supplied result: unavailable',self.check(json.loads(Path('example.json').read_text())))
 def test_boundaries(self):
  for v in ([{}],[{'value':'0'}],[{'value':'999999999999.000000000001'},{'value':'999999999999.000000000002'}],[{'value':'999999999999'}]*128):self.check(dict(values=v,places=2,mode='half_even'))
 def test_refusal(self):
  with self.assertRaises(ValueError):render({})
if __name__=='__main__':unittest.main()
