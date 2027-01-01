import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from total_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
def lbl(x,p=0,m='half_even'):return dict(display=x,places=p,mode=m)
def obj(labels,t):return dict(declared_ids=[str(i) for i in range(len(labels))],records=[dict(id=str(i),value=v) for i,v in enumerate(labels)],total=t)
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path(__file__).with_name('example.json').read_text()));root=ET.fromstring(s)
  self.assertEqual(root.get('viewBox'),'0 0 720 236');self.assertIn('Unknown (missing labels)',s)
  self.assertIn('Observed subtotal only: (1/5, 2/5)',s);self.assertIn('Reported total label: [7/20, 9/20]',s)
  self.assertIn('fill="#ffffff"',s);self.assertFalse(root.findall('.//s:script',NS))
 def test_singleton_and_incompatible(self):
  s=render(obj([lbl('0')],lbl('1',0,'half_up')));self.assertIn('Complete intersection: [1/2, 1/2]',s)
  self.assertIn('No compatible total',render(obj([lbl('0')],lbl('1'))))
 def test_tiny_and_large(self):
  a=lbl('0.'+'0'*32,32);s=render(obj([a],lbl('1')))
  self.assertIn('Nonzero interval below diagram resolution',s)
  huge=str(10**22);s=render(obj([lbl(huge),lbl('-'+huge)],lbl('0')))
  self.assertIn('Observed subtotal only: [-1, 1]',s)
if __name__=='__main__':unittest.main()
