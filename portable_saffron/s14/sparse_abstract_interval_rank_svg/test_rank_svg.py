import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from rank_svg import svg
NS={"s":"http://www.w3.org/2000/svg"}
class Test(unittest.TestCase):
    def test_sample(self):
        root=ET.fromstring(svg(json.loads(Path("example.json").read_text())))
        self.assertIn("no joint ordering",root.find("s:desc",NS).text.lower())
        self.assertEqual(len(root.findall("s:circle",NS)),1)
        self.assertIn("Unavailable: absent","".join(root.itertext()))
    def test_max(self):
        ids=[f"x{i:02}" for i in range(64)]
        r=ET.fromstring(svg(dict(declared=ids,items={k:["0","1"] for k in ids},places=2,mode="half_even")))
        self.assertEqual(len(r.findall("s:path",NS)),65)
        self.assertEqual(r.findall("s:path",NS)[-1].get("d").split()[:6],["M","184","2400","H","576","M"])
    def test_empty_and_single(self):
        a=dict(declared=["a"],items={},places=2,mode="half_even")
        self.assertNotIn("<circle",svg(a));a["items"]={"a":["0","1"]}
        self.assertIn('cx="380"',svg(a))
    def test_long_label_geometry(self):
        k="W"*32
        r=ET.fromstring(svg(dict(declared=[k,"x"],items={k:["0","1"],"x":["0","1"]},places=2,mode="half_even")))
        self.assertEqual(r.get("viewBox").split()[2],"1076")
        self.assertIn(k,"".join(r.itertext()))
        self.assertTrue(r.findall("s:path",NS)[1].get("d").startswith("M 480 "))
if __name__=="__main__":unittest.main()
