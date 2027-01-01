import unittest,json
from pathlib import Path
from rank_csv import export,read_rows,FIELDS
def obj(ids,v):return dict(declared=ids,items=v,places=2,mode="half_even")
class CSV(unittest.TestCase):
    def test_sample(self):
        r=read_rows(export(json.loads(Path("example.json").read_text())))
        self.assertEqual(len(r),19);self.assertEqual(len(FIELDS),20)
        self.assertEqual([x["state"] for x in r[12:]],["absent","null","blank","invalid","observed","observed","observed"])
        self.assertTrue(all(not x["full_available"] for x in r[12:]))
    def test_text(self):
        x='β,"\r\n😀';r=read_rows(export(obj(["a","b","c"],{"a":x,"b":None,"c":" "})))
        self.assertEqual(r[-3]["raw"],x);self.assertEqual(r[-2]["state"],"null");self.assertEqual(r[-1]["state"],"blank")
    def test_max(self):
        ids=[f"x{i:02}" for i in range(64)]
        rows=read_rows(export(obj(ids,{k:["0","1"] for k in ids})))
        self.assertEqual(len(rows),76)
        self.assertTrue(all((x["rank_min"],x["rank_max"],x["possible_ties"],x["fraction_min"],x["fraction_max"],x["certified"],x["full_available"])==(1,64,63,"0","1",None,True) for x in rows[12:]))
    def test_refusals(self):
        s=export(obj(["a"],{}))
        for bad in [s.replace("kind,","bad,",1),s.replace("null","NaN",1),s+"bad\r\n",s.split("\r\n")[0]+"\r\n"]:
            with self.assertRaises(ValueError):read_rows(bad)
        with self.assertRaises(ValueError):export(obj(["a"],{"a":"x"*4096}))
if __name__=="__main__":unittest.main()
