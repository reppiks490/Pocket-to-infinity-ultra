import unittest
from xml.etree import ElementTree as E
from budget_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
class Test(unittest.TestCase):
 def test_bars(self):
  a=render();self.assertEqual(a,render());r=E.fromstring(a);gs=r.findall('.//s:g/s:g',NS);self.assertEqual(len(gs),10)
  for g in gs:
   v,scale=int(g.get('data-value')),int(g.get('data-scale'));rs=g.findall('s:rect',NS);self.assertEqual(rs[0].get('width'),'440');w=v*440//scale;self.assertEqual(len(rs),2 if w else 1)
   if w:self.assertEqual(int(rs[1].get('width')),w)
   self.assertEqual(g.findtext('s:text',namespaces=NS),f'{v:,}')
  self.assertFalse(r.findall('.//s:script',NS))
if __name__=='__main__':unittest.main()
