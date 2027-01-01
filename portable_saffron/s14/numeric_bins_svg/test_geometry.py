import json,unittest,xml.etree.ElementTree as ET
from pathlib import Path
from geometry import render,px
from fractions import Fraction
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path("example.json").read_text()));root=ET.fromstring(s)
  self.assertIn("Below: 1; above: 1",s);self.assertIn("share 1/4",s);self.assertIn('width="48"',s);self.assertTrue(root.tag.endswith("svg"));self.assertEqual(px(Fraction(3,4),192),144)
 def test_max(self):
  o={"grid":{"mode":"uniform","lower":"0","upper":"64","bins":64,"places":0},"items":[{"id":str(i),"value":str(i),"weight":"0"} for i in range(64)]}
  s=render(o);self.assertEqual(s.count("<title>Bin "),64);self.assertEqual(s.count(">N/A</text>"),64);self.assertIn("height=\"2536\"",s)
 def test_zero_unknown(self):
  o={"grid":{"mode":"uniform","lower":"0","upper":"3","bins":3,"places":0},"items":[{"id":"a","value":"0","weight":"0"},{"id":"b","value":"1"},{"id":"c","value":"2","weight":"1"}]}
  s=render(o);self.assertIn(">0%</text>",s);self.assertIn(">N/A</text>",s);self.assertIn(">100.0%</text>",s)
  o["grid"]["bins"]=65
  with self.assertRaises(ValueError):render(o)
if __name__=="__main__":unittest.main()
