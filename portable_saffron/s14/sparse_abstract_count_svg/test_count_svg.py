import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from count_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
def lbl(x):return dict(display=x,places=0,mode='half_even')
def obj(n,ids,rs):return dict(denominator=n,declared_ids=ids,records=[dict(id=i,value=v) for i,v in rs])
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path('example.json').read_text()));root=ET.fromstring(s)
  self.assertEqual(root.get('viewBox'),'0 0 720 362')
  self.assertIn('Independent: 335–345',s);self.assertIn('Independent: 0–5',s)
  self.assertNotIn('Complete partition:',s);self.assertIn('absent',s);self.assertFalse(root.findall('.//s:script',NS))
 def test_complete(self):
  s=render(obj(1000,['a','b','c'],[('a',lbl('99')),('b',lbl('0')),('c',lbl('0'))]))
  self.assertIn('Complete partition: 990–994',s);self.assertIn('Independent: 986–994',s)
  self.assertIn('Impossible label',render(obj(3,['a'],[('a',lbl('50'))])))
 def test_max(self):
  ids=[str(i) for i in range(64)];root=ET.fromstring(render(obj(64,ids,[(i,lbl('2')) for i in ids])))
  self.assertEqual(root.get('height'),str(110+42*64));self.assertEqual(len(root.findall('.//s:circle',NS)),128)
if __name__=='__main__':unittest.main()
