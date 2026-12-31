import json,subprocess,sys,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("mean_bounds.py")
def run(rows,columns=None):
    p=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({"columns":columns or [{"name":"x","lower":0,"upper":10}],"rows":rows}).encode(),capture_output=True)
    return p.returncode,json.loads(p.stdout)
class Bounds(unittest.TestCase):
    def test_missing_and_zero(self):
        rc,x=run([{"x":0},{"x":8},{},{"x":None},{"x":" "}])
        self.assertEqual(rc,0);r=x["columns"][0]
        self.assertEqual(r["observed_mean"],"4")
        self.assertEqual(r["observed_count"],2)
        self.assertEqual(r["full_mean_bounds"],["8/5","38/5"])
        self.assertEqual((r["counts"]["zero"],r["counts"]["absent"],r["counts"]["null"],r["counts"]["blank"]),(1,1,1,1))
    def test_all_missing(self):
        _,x=run([{},{"x":None}])
        r=x["columns"][0];self.assertIsNone(r["observed_mean"]);self.assertEqual(r["full_mean_bounds"],["0","10"])
    def test_no_missing(self):
        _,x=run([{"x":0},{"x":8}])
        self.assertEqual(x["columns"][0]["full_mean_bounds"],["4","4"])
    def test_invalid_is_not_missing(self):
        _,x=run([{"x":True},{"x":"7"},{"x":[]},{"x":4}])
        r=x["columns"][0];self.assertIsNone(r["full_mean_bounds"])
        self.assertEqual((r["counts"]["boolean"],r["counts"]["text"],r["counts"]["other"]),(1,1,1))
    def test_outside_assumed_range(self):
        _,x=run([{"x":11},{}]);self.assertIsNone(x["columns"][0]["full_mean_bounds"])
    def test_distinct_columns(self):
        _,x=run([{"x":2,"y":-3},{"y":-1}], [{"name":"x","lower":0,"upper":10},{"name":"y","lower":-5,"upper":0}])
        self.assertEqual([r["full_mean_bounds"] for r in x["columns"]],[["1","6"],["-2","-2"]])
    def test_exact_fraction(self):
        _,x=run([{"x":0.1},{"x":0.2},{}])
        self.assertEqual(x["columns"][0]["observed_mean"],"3/20")
        self.assertEqual(x["columns"][0]["full_mean_bounds"],["1/10","103/30"])
    def test_invalid_bounds(self):
        self.assertEqual(run([{}],[{"name":"x","lower":10,"upper":0}])[0],2)
        self.assertEqual(run([{}],[{"name":"x","lower":False,"upper":10}])[0],2)
    def test_bound_rows(self):
        self.assertEqual(run([])[0],2)
        self.assertEqual(run([{}]*65)[0],2)
if __name__=="__main__":unittest.main()
