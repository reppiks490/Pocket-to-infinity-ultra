import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from difference_svg import svg,spans
from sparse_difference import sparse
def obj(a,b):return dict(left=a,right=b,places=2,mode="half_even")
class SVG(unittest.TestCase):
    def test_sample(self):
        d=json.loads(Path("example.json").read_text());self.assertEqual(spans(sparse(d)),[("known","0","1"),("uncovered","1","3"),("known","3","4"),("uncovered","4","7")]);r=ET.fromstring(svg(d));self.assertEqual(r.get("height"),"254");self.assertEqual(svg(d),svg(d))
    def test_max(self):
        d=obj([{"x":str(2*i),"y":"1"} for i in range(32)],[{"x":str(2*i+1),"y":"0"} for i in range(32)])
        self.assertEqual(len(spans(sparse(d))),61);r=ET.fromstring(svg(d));self.assertEqual(r.get("height"),"2306");self.assertEqual(len(r.findall(".//{http://www.w3.org/2000/svg}rect")),62)
    def test_point_and_tiny(self):
        a=[{"x":"0","y":"0"},{"x":"1/999999999999","y":"0"}];b=[{"x":"0","y":"1"},{"x":"1","y":"1"}]
        self.assertIn("0 to 1/999999999999",svg(obj(a,b)))
        self.assertIn("No positive-length",svg(obj(a,[{"x":"1","y":"0"},{"x":"2","y":"0"}])))
        with self.assertRaises(ValueError):svg(obj(a[:1],b))
if __name__=="__main__":unittest.main()
