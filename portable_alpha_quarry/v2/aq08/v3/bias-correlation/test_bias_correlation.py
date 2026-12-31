"""Independent candidate bias extrema and Cartesian threshold oracle."""
import json,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
def req(a="13",b="10",u="2",v="1",lo="-1",hi="1",k="2",bl="-4",bh="1"):
    return {"correlation_request":{"left":{"name":"a","unit":"m","value":a,"standard_uncertainty":u},"right":{"name":"b","unit":"m","value":b,"standard_uncertainty":v},"correlation_bounds":None if lo is None and hi is None else {"lower":lo,"upper":hi},"k":k},
       "contrast_offset":{"unit":"m","lower":bl,"upper":bh},"range_relationship":"independent_cartesian"}
def invoke(q,raw=False):
    cmd=[sys.executable,"-B",str(Path(globals().get("__file__","test_bias_correlation.py")).with_name("bias_correlation.py"))]
    p=subprocess.run(cmd,input=q if raw else json.dumps(q),capture_output=True,text=True,timeout=12)
    return p.returncode,json.loads(p.stdout)
class Tests(unittest.TestCase):
    def check(self,q):
        rc,o=invoke(q);self.assertEqual(rc,0,o);p=q["correlation_request"]
        d=F(p["left"]["value"])-F(p["right"]["value"]);u,v=[F(p[k]["standard_uncertainty"]) for k in ("left","right")];k=F(p["k"])
        a,b=[F(q["contrast_offset"][x]) for x in ("lower","upper")]
        # Enumerate all possible square extrema (endpoints and actual interior zero).
        offsets={a,b}
        if a<=-d<=b:offsets.add(-d)
        margins={(d+x)**2 for x in offsets};B=p["correlation_bounds"];rho=[F(B["lower"]),F(B["upper"])] if B else [F(0)]
        slack=[(d+x)**2-k*k*(u*u+v*v-2*u*v*r) for x in offsets for r in rho]
        self.assertEqual([F(o["squared_margin_range_exact"][x]) for x in ("minimum","maximum")],[min(margins),max(margins)])
        self.assertEqual([F(o["slack_range_exact"][x]) for x in ("minimum","maximum")],[min(slack),max(slack)])
        rel=[]
        if min(slack)<0:rel.append("below")
        if min(slack)<=0<=max(slack):rel.append("equal")
        if max(slack)>0:rel.append("above")
        self.assertEqual(o["possible_relations"],rel);self.assertEqual(o["robust_relation"],rel[0] if len(rel)==1 else "mixed")
        self.assertEqual({F(x) for x in o["minimizing_offset_exact"]},{x for x in offsets if (d+x)**2==min(margins)})
        self.assertEqual({F(x) for x in o["maximizing_offset_exact"]},{x for x in offsets if (d+x)**2==max(margins)})
        self.assertTrue(all(o["checks"].values()));return o
    def test_zero_interior_and_tied_max(self):
        o=self.check(req(bl="-5",bh="-1"));self.assertEqual(o["minimizing_offset_exact"],["-3/1"]);self.assertEqual(o["maximizing_offset_exact"],["-5/1","-1/1"])
        self.assertEqual(o["squared_margin_range_exact"],{"minimum":"0/1","maximum":"4/1"})
    def test_witness_straddle_and_robust(self):
        o=self.check(req());self.assertEqual(o["possible_relations"],["below","equal","above"])
        self.assertEqual(self.check(req(bl="100",bh="101"))["robust_relation"],"above")
        self.assertEqual(self.check(req(bl="-3",bh="-3"))["robust_relation"],"below")
    def test_zero_singular_null_k0(self):
        for q in [req(u="2",v="2",lo="1",hi="1",bl="-3",bh="-3"),req(u="0",v="1",lo=None,hi=None),req(u="0",v="0",lo=None,hi=None),req(k="0"),req(k="0",bl="-3",bh="-3")]:self.check(q)
    def test_random_oracle(self):
        rng=random.Random(817)
        for _ in range(26):
            a,b=[rng.randint(-20,20) for _ in range(2)];lo,hi=sorted(rng.randint(-10,10) for _ in range(2));bl,bh=sorted(rng.randint(-60,60) for _ in range(2))
            self.check(req(str(a),str(b),str(rng.randint(1,20)/10),str(rng.randint(1,20)/10),str(lo/10),str(hi/10),str(rng.randrange(4)),str(bl/10),str(bh/10)))
    def test_refusals(self):
        q=req();q["range_relationship"]="correlated";self.assertEqual(invoke(q),(2,{"error":"cartesian_relationship_required"}))
        q=req();q["contrast_offset"]["unit"]="s";self.assertEqual(invoke(q),(2,{"error":"offset_unit_mismatch"}))
        self.assertEqual(invoke(req(bl="2",bh="1")),(2,{"error":"offset_bounds_order"}))
        self.assertEqual(invoke(req(lo="1",hi="-1")),(2,{"error":"correlation_bounds_order"}))
        self.assertEqual(invoke(req(u="0")),(2,{"error":"zero_uncertainty_requires_null_bounds"}))
        self.assertEqual(invoke(req(u=".000000000001",v=".000000000001")),(2,{"error":"covariance_precision_bridge_refused"}))
        self.assertEqual(invoke('{"x":1,"x":2}',True),(2,{"error":"duplicate_json_key"}))
if __name__=="__main__":unittest.main()
