import json,pathlib,random,subprocess,sys,unittest
from fractions import Fraction as F
SCRIPT=pathlib.Path(__file__).resolve().parent/"calibration.py"
def run(req):
    data=req if isinstance(req,bytes) else json.dumps(req).encode()
    cmd=[sys.executable,"-I","-B"]
    cmd+=["-c",CALIBRATION_SOURCE] if "CALIBRATION_SOURCE" in globals() else [str(SCRIPT)]
    p=subprocess.run(cmd,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20)
    assert not p.stderr,p.stderr
    return p.returncode,json.loads(p.stdout)
def request(rows,edges=None,empty="include"):
    return {"observations":[{"probability":p,"event":y} for p,y in rows],
            "edges":[0,.5,1] if edges is None else edges,"empty_bins":empty}
class Tests(unittest.TestCase):
    def test_nonzero_residual(self):
        rc,r=run(request([(.1,0),(.4,1)]));self.assertEqual(rc,0)
        g=r["grouped_decomposition"]
        self.assertEqual({k:g[k] for k in ("raw_brier","reliability","resolution","uncertainty","group_mean_brier","residual")},
                         {"raw_brier":"37/200","reliability":"1/16","resolution":"0","uncertainty":"1/4",
                          "group_mean_brier":"5/16","residual":"-51/400"})
        self.assertEqual(r["exact_probability_decomposition"]["residual"],"0")
        self.assertTrue(g["identity_exact"])
    def test_positive_residual(self):
        rc,r=run(request([(.1,0),(.4,0)]));self.assertEqual(rc,0)
        self.assertEqual(r["grouped_decomposition"]["residual"],"9/400")
    def test_boundaries_and_ties(self):
        rc,r=run(request([(0,0),(.2,1),(.2,0),(.7,1),(1,1)],edges=[0,.2,.7,1]))
        self.assertEqual(rc,0)
        self.assertEqual([b["count"] for b in r["bins"]],[1,2,2])
        self.assertEqual([b["upper_inclusive"] for b in r["bins"]],[False,False,True])
        self.assertEqual(r["distinct_probabilities"],4);self.assertEqual(r["repeated_probability_groups"],1)
        self.assertEqual(r["exact_probability_decomposition"]["residual"],"0")
    def test_empty_bins(self):
        for policy in ("include","omit"):
            rc,r=run(request([(0,0)],empty=policy));self.assertEqual(rc,0);self.assertEqual(r["empty_bin_count"],1)
            self.assertEqual(len(r["bins"]),2 if policy=="include" else 1)
            if policy=="include":self.assertIsNone(r["bins"][1]["event_rate"])
        self.assertEqual(run(request([(0,0)],empty="reject")),(2,{"error":"empty_bin"}))
    def test_refusals(self):
        cases=[(request([]),"row_count"),(request([(1.1,1)]),"probability_range"),
               (request([(True,1)]),"probability_type"),(request([("0.2",0)]),"probability_type"),
               (request([(.5,True)]),"event_invalid"),(request([(.5,2)]),"event_invalid"),
               (request([(.5,1)],edges=[0,.4,.4,1]),"edge_order"),
               (request([(.5,1)],edges=[.1,1]),"edge_order"),
               (request([(.5,1)],empty="drop"),"empty_policy"),
               (request([(1e-42,1)]),"probability_precision_limit"),
               (request([(0,0)]*10001),"row_count")]
        for req,why in cases:self.assertEqual(run(req),(2,{"error":why}),why)
    def test_json_limits(self):
        for raw,why in [(b"{","invalid_request"),(b'{"a":1,"a":2}',"duplicate_json_key"),(b'NaN',"nonfinite"),(b" "*(2*1024*1024+1),"input_limit")]:
            self.assertEqual(run(raw),(2,{"error":why}))
    def test_perfect_and_single(self):
        rc,r=run(request([(0,0),(1,1)]));self.assertEqual(rc,0)
        self.assertEqual(r["grouped_decomposition"]["raw_brier"],"0")
        self.assertEqual(r["grouped_decomposition"]["reliability"],"0")
        self.assertEqual(r["grouped_decomposition"]["resolution"],"1/4")
        rc,r=run(request([(.5,1)]));self.assertEqual(rc,0)
        self.assertEqual(r["grouped_decomposition"]["uncertainty"],"0")
    def test_independent_oracle(self):
        rng=random.Random(207)
        for _ in range(32):
            rows=[(rng.choice([0,.1,.25,.5,.75,.9,1]),rng.randrange(2)) for _ in range(rng.randrange(1,60))]
            edges=[0,.25,.5,.75,1]
            rc,r=run(request(rows,edges));self.assertEqual(rc,0)
            rows=[(F(str(p)),y) for p,y in rows];edges=list(map(lambda v:F(str(v)),edges))
            n=len(rows);rate=F(sum(y for p,y in rows),n)
            raw=sum((p-y)**2 for p,y in rows)/n
            explicit=[[(p,y) for p,y in rows if lo<=p<hi or hi==1 and p==1] for lo,hi in zip(edges,edges[1:])]
            g=r["grouped_decomposition"];grouped=F();rel=F();res=F();correction=F()
            for i,items in enumerate(explicit):
                k=len(items);self.assertEqual(r["bins"][i]["count"],k)
                if not k:continue
                avg=sum(p for p,y in items)/k
                rate_i=F(sum(y for p,y in items),k)
                grouped+=sum((avg-y)**2 for p,y in items)/n
                rel+=F(k,n)*(avg-rate_i)**2
                res+=F(k,n)*(rate_i-rate)**2
                # Pairwise identity independent of centered-moment implementation.
                correction+=sum((p-q)**2-2*(p-q)*(y-z) for p,y in items for q,z in items)/(2*k*n)
            self.assertEqual(F(g["raw_brier"]),raw);self.assertEqual(F(g["group_mean_brier"]),grouped)
            self.assertEqual(F(g["reliability"]),rel);self.assertEqual(F(g["resolution"]),res)
            self.assertEqual(F(g["residual"]),raw-grouped);self.assertEqual(F(g["residual"]),correction)
            self.assertEqual(F(g["uncertainty"]),rate*(1-rate))
            self.assertEqual(r["exact_probability_decomposition"]["residual"],"0")
if __name__=="__main__":unittest.main()
