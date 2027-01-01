import unittest,json
from pathlib import Path
from product_csv import export,read_rows,FIELDS
def side(v):return {"length":len(v),"values":{str(i):x for i,x in enumerate(v)}}
def obj(a,b):return dict(left=a,right=b,places=2,mode="half_even")
class CSV(unittest.TestCase):
    def test_sample(self):
        r=read_rows(export(json.loads(Path("example.json").read_text())))
        self.assertEqual(len(r),36);self.assertEqual(len(FIELDS),16)
        self.assertEqual([x["state"] for x in r if x["kind"]=="input"],["absent","observed","null","blank","observed","observed","invalid","observed"])
        v=[x for x in r if x["kind"]=="coefficient"]
        self.assertEqual(v[1]["known_sum"],"0");self.assertIsNone(v[1]["full_exact"])
    def test_unicode(self):
        x='β,"\r\n😀'
        r=read_rows(export(obj(side([x]),side(["1"]))))
        self.assertEqual(r[21]["raw"],x);self.assertEqual(r[21]["state"],"invalid")
    def test_max(self):
        r=read_rows(export(obj(side(["1"]*32),side(["1"]*32))))
        self.assertEqual(len(r),148)
        self.assertEqual([x["full_exact"] for x in r[85:]],list(map(str,list(range(1,33))+list(range(31,0,-1)))))
    def test_refusal(self):
        s=export(obj(side(["1"]),side(["1"])))
        for bad in (s.replace("kind,","bad,",1),s.replace("null","NaN",1),s+"bad\r\n",s.split("\r\n")[0]+"\r\n"):
            with self.assertRaises(ValueError):read_rows(bad)
        with self.assertRaises(ValueError):export(obj(side(["x"*4096]),side(["1"])))
if __name__=="__main__":unittest.main()
