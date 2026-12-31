import json, subprocess, sys, unittest, pathlib
SOURCE=pathlib.Path(__file__).with_name("crosswalk.py").read_text() if "__file__" in globals() else SOURCE
def cli(req):
    b=req if isinstance(req,bytes) else json.dumps(req).encode()
    p=subprocess.run([sys.executable,"-I","-B","-c",SOURCE],input=b,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
    return p.returncode,json.loads(p.stdout)
def env(r): return {"records":[r],"entries":1}
class TestAQ06(unittest.TestCase):
    def test_normal(self):
        r={"TY":["JOUR"],"TI":["Example <literal>"],"AU":["Beta, Ada","Group","Alpha, Zoë"],"JO":["J"],"PY":["2024/02/29/"],"SP":["1"],"EP":["3"],"XX":["unknown","again"]}
        self.assertEqual(cli(env(r)),(0,{"items":[{"id":"ris-1","type":"article-journal","title":"Example <literal>","container-title":"J","author":[{"literal":s} for s in r["AU"]],"issued":{"date-parts":[[2024,2,29]]},"page":"1-3"}],"reports":[{"id":"ris-1","unmapped":{"XX":["unknown","again"]}}]}))
    def test_no_author(self):
        code,out=cli(env({"TY":["BOOK"],"T1":["Sample"],"Y1":["2026"]}))
        self.assertEqual(code,0); self.assertNotIn("author",out["items"][0]);self.assertEqual(out["items"][0]["issued"],{"date-parts":[[2026]]})
    def test_identical_aliases(self):
        c,o=cli(env({"TY":["JOUR"],"TI":["A"],"T1":["A"],"PY":["2024"],"Y1":["2024"]}));self.assertEqual(c,0);self.assertEqual(o["reports"][0]["unmapped"],{})
    def test_multiple(self):
        c,o=cli({"records":[{"TY":["BOOK"]},{"TY":["CHAP"],"A1":["B","A"]}],"entries":2});self.assertEqual(c,0);self.assertEqual([i["id"] for i in o["items"]],["ris-1","ris-2"]);self.assertEqual(o["items"][1]["author"],[{"literal":"B"},{"literal":"A"}])
    def test_refusals(self):
        for r in [{"TY":["JOUR","BOOK"]},{"TY":["ZZZZ"]},{"TY":["JOUR"],"TI":["A"],"T1":["B"]},{"TY":["JOUR"],"PY":["2023/02/29"]},{"TY":["JOUR"],"PY":["2024"],"Y1":["2025"]},{"TY":["JOUR"],"AU":["A"],"A1":["B"]},{"TY":["JOUR"],"AU":[" "]},{"TY":["JOUR"],"EP":["3"]},{"TY":["JOUR"],"TI":["a","b"]},{"TY":["JOUR"],"XX":1},{"TY":["JOUR"],"xx":["a"]}]:
            with self.subTest(r=r): self.assertEqual(cli(env(r)),(2,{"error":"invalid_request"}))
    def test_envelope_limits(self):
        for x in [{"records":[],"entries":0},{"records":[{"TY":["BOOK"]}],"entries":True},{"records":[{"TY":["BOOK"]}],"entries":2}, b'{"records":[],"entries":0,"entries":1}',b' '*1048577,env({"TY":["BOOK"],"XX":["x"*8193]})]:
            self.assertEqual(cli(x),(2,{"error":"invalid_request"}))
    def test_batch_limit(self):
        self.assertEqual(cli({"records":[{"TY":["BOOK"]}]*512,"entries":512})[0],0)
        self.assertEqual(cli({"records":[{"TY":["BOOK"]}]*513,"entries":513})[0],2)
if __name__=="__main__": unittest.main()
