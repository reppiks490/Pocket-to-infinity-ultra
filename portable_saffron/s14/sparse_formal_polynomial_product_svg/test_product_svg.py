import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from product_svg import svg
NS={"s":"http://www.w3.org/2000/svg"}
def side(v):return {"length":len(v),"values":{str(i):x for i,x in enumerate(v)}}
class Diagram(unittest.TestCase):
    def test_sample(self):
        r=ET.fromstring(svg(json.loads(Path("example.json").read_text())))
        self.assertIn("not coefficient magnitude","".join(r.itertext()))
        self.assertIn("1/2 · Partial","".join(r.itertext()))
        self.assertIn("0/1 · Unavailable","".join(r.itertext()))
    def test_max(self):
        r=ET.fromstring(svg(dict(left=side(["1"]*32),right=side(["1"]*32),places=2,mode="half_even")))
        filled=[x for x in r.findall("s:rect",NS) if x.get("fill")=="#0f766e"]
        self.assertEqual(len(filled),63);self.assertTrue(all(x.get("width")=="400" for x in filled))
    def test_small_partial(self):
        a=side(["1"]*32);b={"length":32,"values":{"0":"1"}}
        r=ET.fromstring(svg(dict(left=a,right=b,places=2,mode="half_even")))
        filled=[int(x.get("width")) for x in r.findall("s:rect",NS) if x.get("fill")=="#0f766e"]
        self.assertEqual(min(filled),13)
        self.assertIn("1/32 · Partial","".join(r.itertext()))
if __name__=="__main__":unittest.main()
