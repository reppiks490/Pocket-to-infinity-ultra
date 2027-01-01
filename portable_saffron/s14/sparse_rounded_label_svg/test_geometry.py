import unittest,json,xml.etree.ElementTree as ET
from pathlib import Path
from geometry import render
def r(i,d,p=0,m='half_even'):return {'id':i,'label':{'display':d,'places':p,'mode':m}}
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path('example.json').read_text()));root=ET.fromstring(s);self.assertEqual(s.count('data-status="point"'),1);self.assertIn('complete status unknown',s);self.assertEqual(s.count('data-status="interval"'),2);self.assertIn('fill="#ffffff" stroke="#146044"',s);self.assertTrue(root.tag.endswith('svg'))
 def test_max_and_subpixel(self):
  s=render({'items':[r(str(i),'0.00',2) for i in range(64)]});self.assertEqual(s.count('data-status="interval"'),65)
  s=render({'items':[r('a','0'),r('b','0.'+'0'*32,32)]});self.assertIn('subpixel interval',s);self.assertNotIn('data-status="point"',s)
 def test_empty_unknown_refusal(self):
  s=render({'items':[r('a','0',0,'half_up'),r('b','1',0,'half_up')]});self.assertIn('data-status="empty"',s);self.assertNotIn('>singleton</text>',s)
  s=render({'items':[{'id':'a'}]});self.assertIn('data-status="unknown"',s)
  with self.assertRaises(ValueError):render({'items':[{'id':str(i)} for i in range(65)]})
if __name__=='__main__':unittest.main()
