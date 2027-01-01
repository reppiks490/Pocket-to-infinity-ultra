import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from category_svg import svg
def d(a,b,lo="0",hi="7"):return dict(domain=[lo,hi],left=a,right=b,places=2,mode="half_even")
def bars(s):return {x.get("data-category"):(x.get("width"),x.get("data-length")) for x in ET.fromstring(s).iter() if x.get("data-category")}
class SVG(unittest.TestCase):
    def test_sample(self):
        x=json.loads(Path("example.json").read_text());s=svg(x);self.assertEqual(s,svg(x));self.assertEqual(bars(s)["both_match"],("142","2"));self.assertEqual(bars(s)["right_only"],("357","5"))
    def test_max(self):
        x=d([dict(start=str(4*i+1),end=str(4*i+2),label="a") for i in range(32)],[dict(start=str(4*i+3),end=str(4*i+4),label="b") for i in range(32)],"0","129")
        self.assertEqual(bars(svg(x))["neither"],("251","65"));self.assertEqual(len(bars(svg(x))),5)
    def test_tiny(self):
        x=d([dict(start="100000000000",end="100000000000.000000000001",label="a")],[],"100000000000","100000000001");s=svg(x)
        self.assertEqual(bars(s)["left_only"],("0","1/1000000000000"));self.assertIn("positive, below one pixel",s);self.assertEqual(bars(s)["both_match"],("0","0"))
        with self.assertRaises(ValueError):svg(d([],[],"0","0"))
if __name__=="__main__":unittest.main()
