import hashlib, random, unittest
from fractions import Fraction
from xml.etree import ElementTree as ET
from paired_comparison_svg import render
N={"s":"http://www.w3.org/2000/svg"}
def input(rows):return {"title":"Test & review","before_label":"Initial","after_label":"Final","rows":rows}
class Tests(unittest.TestCase):
    def test_points(self):
        rng=random.Random(129)
        for n in range(1,21):
            rows=[{"label":"Item "+str(i),"before":rng.randint(-10**6,10**6),"after":rng.randint(-10**6,10**6)} for i in range(n)]
            r=render(input(rows));root=ET.fromstring(r["svg"]);lo,hi=r["axis"]
            self.assertEqual(hashlib.sha256(r["svg"].encode()).hexdigest(),r["sha256"])
            self.assertEqual(root.find("s:title",N).text,"Test & review")
            self.assertEqual(len(root.findall(".//s:g[@data-row]",N)),n)
            for i,(row,g) in enumerate(zip(rows,root.findall(".//s:g[@data-row]",N))):
                self.assertEqual(r["rows"][i]["difference"],row["after"]-row["before"])
                for k,x in [("before",int(g.find("s:circle",N).get("cx"))),("after",int(g.find("s:rect",N).get("x"))+5)]:
                    expected=Fraction(220)+Fraction(400*(row[k]-lo),hi-lo)
                    self.assertLessEqual(abs(x-expected),Fraction(1,2))
                self.assertEqual(g.find("s:text",N).text,row["label"])
            self.assertTrue(all(el.tag.rsplit("}",1)[-1] in {"svg","title","desc","rect","g","text","line","circle"} for el in root.iter()))
        print("Independent chart marker comparisons: 420")
    def test_equal(self):
        r=render(input([{"label":"Same","before":0,"after":0}]))
        self.assertEqual(r["axis"],[-1,1]);self.assertEqual(r["rows"][0]["difference"],0)
        root=ET.fromstring(r["svg"]);g=root.find(".//s:g[@data-row]",N)
        self.assertEqual(int(g.find("s:circle",N).get("cx")),420)
        self.assertEqual(int(g.find("s:rect",N).get("x"))+5,420)
    def test_palette(self):
        def lum(h):
            c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
            return sum(k*(v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4) for k,v in zip((0.2126,0.7152,0.0722),c))
        for c in ("174A7E","9F311B","111827"):
            self.assertGreater(1.05/(lum(c)+0.05),4.5)
    def test_refusals(self):
        valid={"label":"A","before":1,"after":2}
        cases=[None,{},input([]),input([valid]*21),input([valid,valid]),input([{**valid,"before":True}]),input([{**valid,"after":1000001}]),input([{**valid,"label":"<tag>"}]),input([{**valid,"label":"A"*21}]),{**input([valid]),"after_label":"Initial"}]
        for a in cases:
            with self.assertRaises(ValueError):render(a)
        print("Refusals:",len(cases))
if __name__=="__main__":unittest.main()
