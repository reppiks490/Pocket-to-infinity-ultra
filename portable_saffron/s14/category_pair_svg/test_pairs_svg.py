import unittest,json
from pathlib import Path
from xml.etree import ElementTree as E
from fractions import Fraction as F
from pairs_svg import render
from sparse_pairs import sparse
NS={'s':'http://www.w3.org/2000/svg'}
class Test(unittest.TestCase):
 def check(self,d):
  a=render(d);self.assertEqual(a,render(d));r=E.fromstring(a);z=sparse(d);self.assertFalse(r.findall('.//s:script',NS));gs=r.findall('.//s:g/s:g',NS);self.assertEqual(len(gs),8)
  for g in gs:
   s=z[g.get('data-scope')];k=g.get('data-metric');v=s[k] if s else None
   rs=g.findall('s:rect',NS);self.assertEqual(rs[0].get('width'),'480')
   self.assertTrue(all(int(q.get('x'))+int(q.get('width'))<=640 and int(q.get('y'))+int(q.get('height'))<=485 for q in rs))
   w=int(F(v)*480) if v is not None else 0;self.assertEqual(len(rs),2 if w else 1)
   if w:self.assertEqual(int(rs[1].get('width')),w)
   self.assertTrue(g.findtext('s:title',namespaces=NS).endswith(': '+(v if v is not None else 'Unavailable')))
  return a
 def test_sample(self):self.assertIn('Unavailable',self.check(json.loads(Path('example.json').read_text())))
 def test_max_and_zero(self):
  def d(c):return dict(categories=[dict(id=f'C{i}',count=k) for i,k in enumerate(c)],places=40,mode='half_even')
  self.check(d([999999999999]*128));self.check(d([0]));self.check(d([1]));self.check(d([999999999999,1]))
 def test_refusal(self):
  with self.assertRaises(ValueError):render({})
if __name__=='__main__':unittest.main()
