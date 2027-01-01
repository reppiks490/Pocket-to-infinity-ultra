import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from weighted_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
def box(a,b,c,d):return dict(value_low=str(a),value_high=str(b),weight_low=str(c),weight_high=str(d))
def obj(ids,rs,p=2):return dict(declared_ids=ids,records=[dict(id=i,value=v) for i,v in rs],places=p,mode='half_even')
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path('example.json').read_text()));root=ET.fromstring(s)
  self.assertEqual(root.get('viewBox'),'0 0 720 258');self.assertIn('Unknown (missing inputs)',s);self.assertIn('Observed exact range: [1, 4]',s);self.assertIn('Observed outward enclosure: [1.00, 4.00]',s);self.assertFalse(root.findall('.//s:script',NS))
 def test_complete(self):
  s=render(obj(['a'],[('a',box(0,1,0,1))]));self.assertIn('Complete exact range: [0, 1]',s);self.assertIn('Zero total possible: True',s)
  self.assertIn('Undefined or no observations',render(obj(['a'],[('a',box(0,1,0,0))])))
 def test_tiny(self):
  s=render(obj(['a'],[('a',box('1/1000000','2/1000000',1,1))],0));self.assertIn('Nonzero interval below diagram resolution',s)
if __name__=='__main__':unittest.main()
