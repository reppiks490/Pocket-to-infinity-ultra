import unittest,json
from pathlib import Path
from mass_csv import export,read_rows,FIELDS
def obj(rows,cols,values):return dict(rows=rows,columns=cols,values=values,places=2,mode="half_even")
class CSV(unittest.TestCase):
    def test_sample(self):
        r=read_rows(export(json.loads(Path("example.json").read_text())))
        self.assertEqual(len(r),31);self.assertEqual(len(FIELDS),21)
        cells=[x for x in r if x["kind"]=="cell"]
        self.assertEqual([x["state"] for x in cells],["observed","null","blank","invalid","observed","observed","observed","observed","absent"])
        self.assertEqual(cells[0]["mass"],"0");self.assertTrue(all(not x["available"] for x in cells))
    def test_unicode(self):
        raw='β,"\r\n😀';r=read_rows(export(obj(["a"],["x"],{"a":{"x":raw}})))
        self.assertEqual(r[-1]["raw"],raw);self.assertEqual(r[-1]["state"],"invalid")
    def test_max(self):
        ids=[str(i) for i in range(8)]
        r=read_rows(export(obj(ids,ids,{i:{j:"1" for j in ids} for i in ids})))
        self.assertEqual(len(r),96);self.assertTrue(all((x["mass"],x["reference"],x["difference"],x["available"])==("1","1","0",True) for x in r[-64:]))
    def test_refusal(self):
        s=export(obj(["a"],["x"],{}))
        for v in (s.replace("kind,","bad,",1),s.replace("null","NaN",1),s+"bad\r\n",s.split("\r\n")[0]+"\r\n"):
            with self.assertRaises(ValueError):read_rows(v)
        with self.assertRaises(ValueError):export(obj(["a"],["x"],{"a":{"x":"x"*4096}}))
if __name__=="__main__":unittest.main()
