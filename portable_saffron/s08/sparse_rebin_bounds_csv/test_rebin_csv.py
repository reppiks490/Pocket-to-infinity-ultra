import unittest,json
from pathlib import Path
from rebin_csv import export,read_rows,FIELDS,MAX_ROWS
def d(a,b,m):return dict(source_edges=a,target_edges=b,mass=m,places=2,mode="half_even")
class CSV(unittest.TestCase):
    def test_sample(self):
        z=read_rows(export(json.loads(Path("example.json").read_text())));self.assertEqual(len(z),23);self.assertEqual(len(FIELDS),25)
        self.assertEqual([x["state"] for x in z if x["kind"]=="source"],["observed","absent","null","blank","invalid","observed"]);t=[x for x in z if x["kind"]=="target"];self.assertEqual([(x["lower"],x["upper"],x["exact"]) for x in t],[("1",None,None),("0",None,None),("0","0","0")])
    def test_literal(self):
        raw='β,"\r\n😀';z=read_rows(export(d(["0","1"],["0","1"],[{"value":raw}])));self.assertEqual(z[14]["raw"],raw);self.assertEqual(z[14]["state"],"invalid")
    def test_max(self):
        a=list(map(str,range(33)));z=read_rows(export(d(a,a,[{"value":"1"}]*32)));self.assertEqual(len(z),MAX_ROWS);self.assertEqual(MAX_ROWS,78);self.assertTrue(all(x["exact"]=="1" for x in z[-32:]))
    def test_refuse(self):
        s=export(d(["0","1"],["0","1"],[{}]))
        for v in (s.replace("kind,","bad,",1),s.replace("null","NaN",1),s+"bad\r\n",s.split("\r\n")[0]+"\r\n"):
            with self.assertRaises(ValueError):read_rows(v)
        with self.assertRaises(ValueError):export(d(["0","1"],["0","1"],[{"value":"x"*4096}]))
if __name__=="__main__":unittest.main()
