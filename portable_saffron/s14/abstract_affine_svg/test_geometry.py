import unittest,json,xml.etree.ElementTree as ET
from pathlib import Path
from geometry import render
def obj(items,mat=[['1','0','1'],['0','1','0']]):return {'matrix':mat,'items':items,'places':0,'mode':'half_even'}
class Tests(unittest.TestCase):
 def test_equal_scale(self):
  s=render(obj([{'id':'a','x':'0','y':'0'},{'id':'b','x':'1','y':'1'},{'id':'c','x':'1'}]))
  root=ET.fromstring(s);ns={'s':'http://www.w3.org/2000/svg'}
  cs=root.findall('.//s:circle',ns);rects=[r for r in root.findall('.//s:rect',ns) if r.get('width')=='8']
  self.assertEqual([(r.get('cx'),r.get('cy')) for r in cs],[('10','205'),('140','75')])
  self.assertEqual([(r.get('x'),r.get('y')) for r in rects],[('136','201'),('266','71')])
  self.assertIn('Complete 2 / 3; excluded 1 incomplete',s);self.assertNotIn('>c:',s)
 def test_degenerate_and_max(self):
  s=render(obj([{'id':str(i),'x':'1','y':'1'} for i in range(64)],[['1','0','0'],['0','1','0']]))
  self.assertEqual(s.count('<circle '),64);self.assertEqual(s.count('width="8" height="8"'),64);self.assertIn('cx="140" cy="140"',s)
 def test_empty_and_refusal(self):
  s=render(obj([{'id':'a','x':'0'}]));self.assertEqual(s.count('No complete points'),2);self.assertNotIn('<circle ',s)
  with self.assertRaises(ValueError):render(obj([{'id':str(i)} for i in range(65)]))
if __name__=='__main__':unittest.main()
