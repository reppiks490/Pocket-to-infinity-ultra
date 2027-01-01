import json,unittest,xml.etree.ElementTree as ET
from pathlib import Path
from geometry import render
def obj(items,k=1):return {'items':items,'order':k,'places':0,'mode':'half_even'}
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path('example.json').read_text()));root=ET.fromstring(s)
  self.assertEqual(sum(s.count('data-state="'+v+'"') for v in ('same','changed','unavailable')),30)
  self.assertEqual(s.count('data-state="changed"'),3);self.assertIn('Order 2; 0..2; a–c; changed',s);self.assertTrue(root.tag.endswith('svg'))
 def test_max(self):
  s=render(obj([{'id':str(i),**({'value':str(i)} if i%8 else {})} for i in range(64)],8));self.assertEqual(s.count('data-state="same"'),224);self.assertEqual(s.count('data-state="unavailable"'),316);self.assertEqual(s.count('data-state="changed"'),0);self.assertIn('8: 0/56',s)
 def test_all_unknown_refusal(self):
  s=render(obj([{'id':'a'},{'id':'b'}]));self.assertEqual(s.count('data-state="unavailable"'),3)
  with self.assertRaises(ValueError):render(obj([{'id':str(i)} for i in range(65)]))
if __name__=='__main__':unittest.main()
