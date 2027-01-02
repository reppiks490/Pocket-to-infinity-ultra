import json,unittest
from pathlib import Path
from xml.etree import ElementTree as E
from bernstein_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
class Test(unittest.TestCase):
 def tiles(self,d):
  a=render(d);self.assertEqual(a,render(d));r=E.fromstring(a)
  self.assertEqual(r.get('viewBox'),'0 0 640 390')
  self.assertFalse(r.findall('.//s:script',NS))
  groups=r.findall('.//s:g/s:g',NS)
  for g in groups:
   q=g.find('s:rect',NS);x,y,w,h=map(int,(q.get('x'),q.get('y'),q.get('width'),q.get('height')))
   self.assertTrue(x>=0 and y>=0 and x+w<=640 and y+h<=390)
  return [g.findtext('s:title',namespaces=NS) for g in groups]
 def test_sample(self):
  v=self.tiles(json.loads(Path('example.json').read_text()));self.assertEqual(v[:7],['0: observed','1: observed','2: absent','3: null','4: blank','5: invalid','6: observed']);self.assertEqual(v[7:],['0: known']+[f'{i}: unavailable' for i in range(1,5)])
 def test_max(self):
  d=dict(coefficients=[{'value':'1/3'}]*13,degree=12,queries=[f'{i}/63' for i in range(64)],places=40)
  v=self.tiles(d);self.assertEqual(len(v),77);self.assertTrue(all(x.endswith(': known') for x in v[13:]))
 def test_refusal(self):
  with self.assertRaises(ValueError):render({})
if __name__=='__main__':unittest.main()
