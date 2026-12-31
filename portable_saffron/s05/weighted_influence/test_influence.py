import json,subprocess,sys,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("influence.py")
def run(rows):
    p=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({"observations":[{"id":i,"value":v,"weight":w} for i,v,w in rows]}).encode(),capture_output=True)
    return p.returncode,json.loads(p.stdout)
class Influence(unittest.TestCase):
    def test_weighted(self):
        rc,x=run([("a","10","1"),("b","20","3")])
        self.assertEqual(rc,0)
        self.assertEqual(x["weighted_mean"],"35/2")
        self.assertEqual(x["effective_sample_size"],"8/5")
        self.assertEqual([r["leave_one_out_mean"] for r in x["observations"]],["20","10"])
        self.assertEqual([r["delta"] for r in x["observations"]],["5/2","-15/2"])
        self.assertEqual(x["most_influential_ids"],["b"])
    def test_zero_weight(self):
        _,x=run([("a","10","1"),("zero","999","0")])
        self.assertIsNone(x["observations"][0]["leave_one_out_mean"])
        self.assertEqual(x["observations"][1]["delta"],"0")
        self.assertEqual(x["effective_sample_size"],"1")
        self.assertEqual(x["most_influential_ids"],[])
    def test_equal_tie(self):
        _,x=run([("a","-1","1"),("b","1","1")])
        self.assertEqual(x["weighted_mean"],"0")
        self.assertEqual(x["most_influential_ids"],["a","b"])
    def test_exact_scale(self):
        a=[("a","0.1","0.2"),("b","0.2","0.4")]
        b=[("a","0.1","2"),("b","0.2","4")]
        _,x=run(a);_,y=run(b)
        self.assertEqual(x["weighted_mean"],y["weighted_mean"])
        self.assertEqual(x["effective_sample_size"],y["effective_sample_size"])
        self.assertEqual(x["weighted_mean"],"1/6")
    def test_invalid_weight(self):
        self.assertEqual(run([("a","1","-1")])[0],2)
        self.assertEqual(run([("a","1","0")])[0],2)
    def test_duplicate(self):
        self.assertEqual(run([("a","1","1"),("a","2","1")])[0],2)
    def test_invalid_value(self):
        self.assertEqual(run([("a",True,"1")])[0],2)
        self.assertEqual(run([("a","NaN","1")])[0],2)
    def test_bound(self):
        self.assertEqual(run([(str(i),"1","1") for i in range(65)])[0],2)
if __name__=="__main__":unittest.main()
