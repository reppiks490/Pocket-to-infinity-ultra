import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from mass_svg import svg
NS={"s":"http://www.w3.org/2000/svg"}
class Diagram(unittest.TestCase):
    def test_sample(self):
        r=ET.fromstring(svg(json.loads(Path("example.json").read_text())))
        self.assertEqual(len(r.findall("s:g",NS)),9)
        for v in ("ZERO","ABSENT","NULL","BLANK","INVALID","OBS"):self.assertIn(v,"".join(r.itertext()))
    def test_max(self):
        ids=[str(i) for i in range(8)]
        r=ET.fromstring(svg(dict(rows=ids,columns=ids,values={i:{j:"1" for j in ids} for i in ids},places=2,mode="half_even")))
        gs=r.findall("s:g",NS);self.assertEqual(len(gs),64)
        self.assertEqual(gs[-1].find("s:rect",NS).get("x"),"700")
        self.assertTrue(all(g.find("s:rect",NS).get("fill")=="#0f766e" for g in gs))
    def test_long(self):
        k="W"*32
        r=ET.fromstring(svg(dict(rows=[k],columns=[k],values={},places=2,mode="half_even")))
        self.assertIn("R1: "+k,"".join(r.itertext()));self.assertIn("C1: "+k,"".join(r.itertext()))
        self.assertEqual(len(r.findall("s:g",NS)),1)
if __name__=="__main__":unittest.main()
