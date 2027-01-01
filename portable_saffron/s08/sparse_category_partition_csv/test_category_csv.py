import unittest,json
from pathlib import Path
from category_csv import export,read_rows,FIELDS,MAX_ROWS
def r(a,b,*v):
    x={"start":str(a),"end":str(b)}
    if v:x["label"]=v[0]
    return x
def d(a,b,lo="0",hi="7"):return dict(domain=[lo,hi],left=a,right=b,places=2,mode="half_even")
class CSV(unittest.TestCase):
    def test_sample(self):
        z=read_rows(export(json.loads(Path("example.json").read_text())));self.assertEqual(len(z),40);self.assertEqual(len(FIELDS),21)
        rows=[x for x in z if x["kind"]=="record"];self.assertEqual([x["state"] for x in rows],["observed","absent","null","blank","invalid","observed","observed"]);self.assertFalse(rows[1]["present"])
        self.assertEqual([x["length"] for x in z if x["kind"]=="category"],["2","0","0","5","0"])
    def test_literal(self):
        raw='β,"\r\n😀';z=read_rows(export(d([r(0,1,raw)],[])));self.assertEqual(z[26]["raw_label"],raw);self.assertEqual(z[26]["state"],"invalid")
    def test_max(self):
        a=d([r(4*i+1,4*i+2,"a") for i in range(32)],[r(4*i+3,4*i+4,"b") for i in range(32)],"0","129")
        z=read_rows(export(a));self.assertEqual(len(z),MAX_ROWS);self.assertEqual(MAX_ROWS,219);self.assertEqual([x["length"] for x in z if x["kind"]=="category"],["0","0","32","32","65"]);self.assertEqual(z[-1]["end"],"129")
    def test_refusal(self):
        s=export(d([],[]))
        for v in (s.replace("kind,","bad,",1),s.replace("null","NaN",1),s+"bad\r\n",s.split("\r\n")[0]+"\r\n"):
            with self.assertRaises(ValueError):read_rows(v)
        with self.assertRaises(ValueError):export(d([r(0,1,"x"*4096)],[]))
        z=read_rows(export(d([r("100000000000","100000000000.000000000001","a")],[],"100000000000","100000000001")));self.assertIsNone(z[11]["display"]);self.assertEqual(z[11]["length"],"1/1000000000000")
if __name__=="__main__":unittest.main()
