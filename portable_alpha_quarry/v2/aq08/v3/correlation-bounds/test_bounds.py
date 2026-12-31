"""Independent endpoint algebra oracle and exact threshold relation CLI checks."""
import json,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
def request(a="12",b="10",u="2",v="1",lo="-1",hi="1",k="2"):
    return {"left":{"name":"a","unit":"m","value":a,"standard_uncertainty":u},"right":{"name":"b","unit":"m","value":b,"standard_uncertainty":v},"correlation_bounds":None if lo is None and hi is None else {"lower":lo,"upper":hi},"k":k}
def invoke(q,raw=False):
    cmd=[sys.executable,"-B",str(Path(globals().get("__file__","test_bounds.py")).with_name("bounds.py"))]
    p=subprocess.run(cmd,input=q if raw else json.dumps(q),capture_output=True,text=True,timeout=12)
    return p.returncode,json.loads(p.stdout)
class Tests(unittest.TestCase):
    def check(self,q):
        rc,o=invoke(q);self.assertEqual(rc,0,o)
        a,b=[F(q[k]["value"]) for k in ("left","right")];u,v=[F(q[k]["standard_uncertainty"]) for k in ("left","right")];k=F(q["k"])
        B=q["correlation_bounds"];r=[F(B["lower"]),F(B["upper"])] if B is not None else [F(0),F(0)]
        # Independent explicit endpoint algebra.
        v0,v1=[u*u+v*v-2*u*v*t for t in r];s0,s1=[(a-b)**2-k*k*t for t in (v0,v1)]
        self.assertEqual([F(o["variance_range_exact"][x]) for x in ("minimum","maximum")],[v1,v0])
        self.assertEqual([F(o["slack_range_exact"][x]) for x in ("minimum","maximum")],[s0,s1])
        rel=[]
        if s0<0:rel.append("below")
        if s0<=0<=s1:rel.append("equal")
        if s1>0:rel.append("above")
        self.assertEqual(o["possible_relations"],rel);self.assertEqual(o["robust_relation"],rel[0] if len(rel)==1 else "mixed")
        slope=2*k*k*u*v;cross=None
        if slope and s0<=0<=s1:cross=r[0]-s0/slope
        self.assertEqual(F(o["threshold_crossing_rho_exact"]) if o["threshold_crossing_rho_exact"] is not None else None,cross)
        self.assertEqual(o["zero_variance_possible"],v1==0);self.assertEqual(o["zero_variance_everywhere"],v0==0)
        self.assertTrue(all(o["checks"].values()))
        return o
    def test_straddle_and_tie(self):
        o=self.check(request(a="13",b="10",u="2",v="1",k="2"))
        self.assertEqual(o["possible_relations"],["below","equal","above"]);self.assertEqual(F(o["threshold_crossing_rho_exact"]),F(11,16))
        self.check(request(a="14",b="10",u="2",v="2",lo="0",hi="0",k="2"))
    def test_singular_zero_and_k0(self):
        for q in [request(u="2",v="2",lo="-1",hi="1"),request(u="2",v="2",lo="1",hi="1"),request(u="0",v="1",lo=None,hi=None),request(u="0",v="0",lo=None,hi=None),request(a="10",b="10",k="0"),request(k="0")]:self.check(q)
    def test_random_oracle(self):
        rng=random.Random(771)
        for _ in range(26):
            u,v=[rng.randint(1,20) for _ in range(2)];lo,hi=sorted([rng.randint(-10,10),rng.randint(-10,10)])
            self.check(request(str(rng.randint(-10,10)),str(rng.randint(-10,10)),str(u/10),str(v/10),str(lo/10),str(hi/10),str(rng.randint(0,3))))
    def test_refusals(self):
        for q,e in [(request(lo="0.9",hi="0.1"),"correlation_bounds_order"),(request(lo="-1.1"),"correlation_bounds"),(request(lo=None,hi=None),"defined_correlation_bounds_required"),(request(u="0"),"zero_uncertainty_requires_null_bounds"),(request(u=".000000000001",v=".000000000001"),"covariance_precision_bridge_refused"),(request(k="-1"),"negative_k")]:
            self.assertEqual(invoke(q),(2,{"error":e}))
        q=request();q["right"]["unit"]="s";self.assertEqual(invoke(q),(2,{"error":"unit_mismatch"}))
        self.assertEqual(invoke('{"x":1,"x":2}',True),(2,{"error":"duplicate_json_key"}))
    def test_endpoint_threshold(self):
        # d=2; u=v=1; k=1: slack =2+2rho, so lower tie at -1, otherwise above
        o=self.check(request(a="2",b="0",u="1",v="1",k="1"));self.assertEqual(o["possible_relations"],["equal","above"])
if __name__=="__main__":unittest.main()
