import json,unittest
from pathlib import Path
from xml.etree import ElementTree as E
from level_svg import render
NS={'s':'http://www.w3.org/2000/svg'}
class Test(unittest.TestCase):
 def test_sample(self):
  r=E.fromstring(render(json.loads(Path(__file__).with_name('example.json').read_text())))
  self.assertEqual(len(r.findall('.//s:circle',NS)),1);self.assertEqual(len(r.findall('.//s:rect',NS)),2)
  self.assertEqual(len([x for x in r.findall('.//s:path',NS) if x.get('stroke-dasharray')]),4)
 def test_max(self):
  o=dict(items=[dict(id=str(i),x=str(10**22+i),y=str((-1)**i)) for i in range(64)],target='0',places=0,mode='half_even');r=E.fromstring(render(o));self.assertEqual(len(r.findall('.//s:circle',NS)),63)
 def test_missing(self):
  r=E.fromstring(render(dict(items=[dict(id='a',x='0')],target='0',places=0,mode='half_even')));self.assertEqual(r.findall('.//s:circle',NS),[])
  with self.assertRaises(ValueError):render({})
if __name__=='__main__':unittest.main()
