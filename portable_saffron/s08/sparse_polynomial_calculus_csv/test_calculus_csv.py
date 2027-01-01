import unittest,json
from pathlib import Path
from calculus_csv import export,read_rows,FIELDS,MAX_ROWS
def d(c,a="0",b="1"):return dict(coefficients=c,bounds=[a,b],places=2,mode="half_even")
class CSV(unittest.TestCase):
    def test_sample(self):
        z=read_rows(export(json.loads(Path("example.json").read_text())));self.assertEqual(len(z),39);self.assertEqual(len(FIELDS),16)
        r=[x for x in z if x["kind"]=="coefficient"];self.assertEqual([x["state"] for x in r],["observed","absent","observed","null","blank","invalid"]);self.assertFalse(r[1]["present"])
        f=[x for x in z if x["id"]=="signed_integral"][0];self.assertEqual(f["known_subtotal"],"14/3");self.assertIsNone(f["full"]);self.assertEqual(f["unknown_degrees"],[4])
    def test_literal(self):
        v='β,"\r\n😀';z=read_rows(export(d([{"value":v}])));self.assertEqual(z[15]["raw"],v);self.assertEqual(z[15]["state"],"invalid")
    def test_max(self):
        z=read_rows(export(d([{"value":"1"}]*32)));self.assertEqual(len(z),MAX_ROWS);self.assertEqual(MAX_ROWS,143);self.assertEqual(z[-1]["exact"],"1/32")
    def test_refuse(self):
        s=export(d([{}]))
        for v in (s.replace("kind,","bad,",1),s.replace("null","NaN",1),s+"bad\r\n",s.split("\r\n")[0]+"\r\n"):
            with self.assertRaises(ValueError):read_rows(v)
        with self.assertRaises(ValueError):export(d([{"value":"x"*4096}]))
if __name__=="__main__":unittest.main()
