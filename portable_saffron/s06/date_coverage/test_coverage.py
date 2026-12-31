import json,subprocess,sys,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("coverage.py")
def run(spans,start="2024-02-27",end="2024-03-04"):
    p=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({"start":start,"end":end,"spans":[{"id":i,"start":s,"end":e} for i,s,e in spans]}).encode(),capture_output=True)
    return p.returncode,json.loads(p.stdout)
class Coverage(unittest.TestCase):
    def test_leap_overlap(self):
        rc,x=run([("a","2024-02-27","2024-03-01"),("b","2024-02-29","2024-03-02")])
        self.assertEqual(rc,0);self.assertEqual(x["days"],6)
        self.assertEqual((x["covered_days"],x["overlap_days"],x["uncovered_days"]),(4,1,2))
        self.assertEqual(x["segments"],[
            {"start":"2024-02-27","end":"2024-02-29","ids":["a"],"days":2},
            {"start":"2024-02-29","end":"2024-03-01","ids":["a","b"],"days":1},
            {"start":"2024-03-01","end":"2024-03-02","ids":["b"],"days":1},
            {"start":"2024-03-02","end":"2024-03-04","ids":[],"days":2}])
    def test_exact_touch(self):
        _,x=run([("a","2024-02-27","2024-03-01"),("b","2024-03-01","2024-03-04")])
        self.assertEqual(x["overlap_days"],0);self.assertEqual(x["uncovered_days"],0)
    def test_clipping_and_disjoint(self):
        _,x=run([("outside","2024-01-01","2024-02-27"),("clip","2024-03-03","2024-03-10")])
        self.assertEqual(x["covered_days"],1);self.assertEqual(x["uncovered_days"],5)
    def test_permutation(self):
        a=[("z","2024-02-27","2024-03-01"),("a","2024-02-29","2024-03-02")]
        _,x=run(a);_,y=run(a[::-1]);self.assertEqual(x["segments"],y["segments"])
    def test_nonleap_century(self):
        _,x=run([],"1900-02-28","1900-03-01");self.assertEqual(x["days"],1)
        _,x=run([],"2000-02-28","2000-03-01");self.assertEqual(x["days"],2)
    def test_invalid(self):
        self.assertEqual(run([],"1900-02-29","1900-03-01")[0],2)
        self.assertEqual(run([],"2024-03-04","2024-03-04")[0],2)
        self.assertEqual(run([("a","2024-03-02","2024-03-01")])[0],2)
    def test_duplicate(self):
        self.assertEqual(run([("a","2024-03-01","2024-03-02"),("a","2024-03-02","2024-03-03")])[0],2)
    def test_horizon(self):
        self.assertEqual(run([],"2000-01-01","2020-01-01")[0],2)
if __name__=="__main__":unittest.main()
