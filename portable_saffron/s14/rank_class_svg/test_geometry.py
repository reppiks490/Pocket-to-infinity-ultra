import unittest
from xml.etree import ElementTree as ET
from geometry import svg
N={'s':'http://www.w3.org/2000/svg'}
class Test(unittest.TestCase):
 def test_mixed(self):
  d={'items':[dict(id='a',left='0',right='0'),dict(id='b',left='0',right='1'),dict(id='c',left='1',right='1'),dict(id='d',left='1',right='1')]};r=ET.fromstring(svg(d));g=r.findall('s:g',N)
  self.assertEqual([z.get('data-count')for z in g],['2','0','1','2','1']);self.assertEqual([z.findall('s:rect',N)[-1].get('width')if len(z.findall('s:rect',N))==2 else '0'for z in g],['100.000','0','50.000','100.000','50.000'])
 def test_max(self):
  d={'items':[dict(id=str(i),left=str(i),right=str(-i))for i in range(64)]};r=ET.fromstring(svg(d));g=r.findall('s:g',N);self.assertEqual(g[1].get('data-count'),'2016');self.assertEqual(g[1].findall('s:rect',N)[1].get('width'),'300.000')
 def test_sparse(self):
  d={'items':[dict(id='a',left='0',right='0'),dict(id='b',left='1',right='1'),dict(id='c')]};h=svg(d);self.assertIn('Known 1 of 3 declared pairs',h);self.assertIn('known_subset',h)
  h=svg({'items':[dict(id='a'),dict(id='b')]});self.assertEqual(h.count('data-count="unknown"'),5)
