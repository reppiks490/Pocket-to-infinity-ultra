import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from calculus_svg import svg
def matrix(s):return {(x.get("data-functional"),int(x.get("data-degree"))):x.get("data-state") for x in ET.fromstring(s).iter() if x.get("data-functional")}
class SVG(unittest.TestCase):
    def test_sample(self):
        x=json.loads(Path("example.json").read_text());s=svg(x);m=matrix(s);self.assertEqual(len(m),30);self.assertEqual(m["signed_integral",1],"Z");self.assertEqual(m["signed_integral",4],"U");self.assertEqual(m["signed_integral",0],"O");self.assertEqual(s,svg(x))
    def test_max(self):
        x=dict(coefficients=[{"value":"1"}]*32,bounds=["0","1"],places=2,mode="half_even");s=svg(x);self.assertEqual(len(matrix(s)),160);self.assertEqual(ET.fromstring(s).get("width"),"1220")
    def test_zero(self):
        x=dict(coefficients=[{}]*4,bounds=["0","0"],places=2,mode="half_even");m=matrix(svg(x));self.assertTrue(all(m["signed_integral",i]=="Z" for i in range(4)));self.assertEqual(m["derivative_at_end",1],"U");self.assertEqual(m["derivative_at_end",0],"Z")
        with self.assertRaises(ValueError):svg({**x,"coefficients":[]})
if __name__=="__main__":unittest.main()
