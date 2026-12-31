import json,subprocess,sys,unittest,tempfile
from pathlib import Path
from fractions import Fraction as F
SCRIPT=Path(__file__).with_name("rational_influence.py")
def run(rows):
    return subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({"observations":rows}).encode(),capture_output=True)
def row(i,v,w):return {"id":str(i),"value":v,"weight":w}
class Rational(unittest.TestCase):
    def good(self,rows):
        p=run(rows);self.assertEqual(p.returncode,0,p.stdout);return json.loads(p.stdout)
    def bad(self,rows):
        p=run(rows);self.assertEqual(p.returncode,2);self.assertIn("error",json.loads(p.stdout))
    def test_nonterminating_rate_weights(self):
        q=self.good([row("a","5/18","1/3"),row("b","1/2","2/3")])
        self.assertEqual(F(q["weighted_mean"]),F(23,54))
        self.assertEqual(q["total_weight"],"1")
        self.assertEqual(q["effective_sample_size"],"9/5")
        self.assertEqual([x["leave_one_out_mean"] for x in q["observations"]],["1/2","5/18"])
        self.assertEqual([x["delta"] for x in q["observations"]],["2/27","-4/27"])
    def test_decimal_and_fraction_equivalence(self):
        a=self.good([row(0,"0.25","0.2"),row(1,"0.5","0.3")])
        b=self.good([row(0,"1/4","1/5"),row(1,"1/2","3/10")])
        for k in ("weighted_mean","effective_sample_size","total_weight","observations","most_influential_ids"):self.assertEqual(a[k],b[k])
    def test_zero_weight(self):
        q=self.good([row(0,"-1/3","2/7"),row(1,"9/11","0")]);self.assertEqual(q["weighted_mean"],"-1/3");self.assertEqual(q["most_influential_ids"],[]);self.assertIsNone(q["observations"][0]["leave_one_out_mean"]);self.assertEqual(q["observations"][1]["delta"],"0")
    def test_max_oracle(self):
        rows=[row(i,f"{i-32}/18",f"{i%5}/7") for i in range(64)]
        q=self.good(rows);xs=[(F(r["value"]),F(r["weight"])) for r in rows]
        t=sum(w for v,w in xs);m=sum(v*w for v,w in xs)/t
        self.assertEqual(F(q["weighted_mean"]),m)
        self.assertEqual(F(q["effective_sample_size"]),t*t/sum(w*w for v,w in xs))
        for i,item in enumerate(q["observations"]):
            others=xs[:i]+xs[i+1:];mm=sum(v*w for v,w in others)/sum(w for v,w in others)
            self.assertEqual(F(item["leave_one_out_mean"]),mm)
            self.assertEqual(F(item["delta"]),mm-m)
    def test_bad_lexical(self):
        for x in ("1/0","1/-2","2+3","1e4","1/2/3",True):
            with self.subTest(x=x):self.bad([row(0,x,"1")])
    def test_negative_and_zero_weight(self):
        self.bad([row(0,"1","-1/3")]);self.bad([row(0,"1","0")])
    def test_duplicate_and_cap(self):
        self.bad([row(0,"1","1"),row(0,"2","1")]);self.bad([row(i,"1","1") for i in range(65)])
    def test_lcm_cap(self):
        self.bad([row(0,"1/999999999999999989","1"),row(1,"1/999999999999999937","1")])
    def test_scaled_magnitude_cap(self):
        self.bad([row(0,"999999999999999999","1"),row(1,"1/2","1")])
if __name__=="__main__":unittest.main()
