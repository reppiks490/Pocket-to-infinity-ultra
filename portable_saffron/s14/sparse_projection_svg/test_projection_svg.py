import unittest,json
from pathlib import Path
from xml.etree import ElementTree as E
from projection_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
class Test(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path(__file__).with_name('example.json').read_text()));r=E.fromstring(s);self.assertEqual(len(r.findall('.//s:rect',NS)),5);self.assertEqual(s.count('>unavailable<'),6);self.assertIn('b R: -2/5',s)
 def test_max(self):
  r=E.fromstring(render(dict(items=[dict(id=str(i),vector=str(i),axis=str(i)) for i in range(32)],places=0,mode='half_even')));self.assertEqual(len(r.findall('.//s:circle',NS)),33);self.assertEqual(r.get('viewBox'),'0 0 640 1492')
 def test_unknown_and_refusal(self):
  s=render(dict(items=[dict(id='a',vector='0',axis='0')],places=0,mode='half_even'));self.assertEqual(s.count('>unavailable<'),2)
  with self.assertRaises(ValueError):render({})
if __name__=='__main__':unittest.main()
