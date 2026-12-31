"""Actual Python/Node canonical parity against pinned AQ08-B fixture and independent algebra."""
import copy,json,hashlib,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
def fixture():return json.loads(Path(globals().get("__file__","test_correlation_projection.py")).with_name("producer-receipt.json").read_text(encoding="utf-8"))
def fmt(x):x=F(x);return str(x.numerator)+"/"+str(x.denominator)
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def both(q,raw=False):
    src=q.encode() if raw else json.dumps(q,ensure_ascii=False).encode()
    root=Path(globals().get("__file__","test_correlation_projection.py")).parent
    cmds=[[sys.executable,"-B",str(root/"correlation_projection.py")],["node",str(root/"correlation_projection.js")]]
    out=[subprocess.run(c,input=src,capture_output=True,timeout=12) for c in cmds]
    return [(p.returncode,p.stdout) for p in out]
def variant(a,b,u,v,lo,hi,k):
    # Independent selected-field receipt algebra; illustrative variants only, not actual producer execution.
    o=fixture();d=F(a)-F(b);k,u,v=F(k),F(u),F(v)
    undef=lo is None;rho=[F(0),F(0)] if undef else [F(lo),F(hi)]
    cov=[u*v*x for x in rho];var=[u*u+v*v-2*x for x in cov];sl=[d*d-k*k*x for x in var]
    relation=lambda x:"below" if x<0 else "above" if x>0 else "equal"
    for i in range(2):
        C,V,S=cov[i],var[i],sl[i];e=o["endpoint_receipts"][i]
        rank=2 if u*u*v*v>C*C else 1 if u or v else 0
        e.update(left_value_exact=fmt(a),right_value_exact=fmt(b),difference_exact=fmt(d),difference_sign="positive" if d>0 else "negative" if d<0 else "zero",k_exact=fmt(k),variance_exact=fmt(V),zero_variance=V==0,margin_squared_exact=fmt(d*d),threshold_squared_exact=fmt(k*k*V),margin_vs_threshold=relation(S),covariance_rank=rank)
        e["diagonal_contributions"][0]["variance_exact"]=fmt(u*u);e["diagonal_contributions"][1]["variance_exact"]=fmt(v*v);e["pair_contributions"][0]["variance_exact"]=fmt(-2*C)
        e["covariance_receipt"]["covariance_exact"]=[[fmt(u*u),fmt(C)],[fmt(C),fmt(v*v)]];e["covariance_receipt"]["covariance_rank"]=rank
        e["matrix_receipt"]["covariance_exact"]=[[fmt(x) for x in row] for row in [[u*u,C,u*u-C],[C,v*v,C-v*v],[u*u-C,C-v*v,V]]];e["matrix_receipt"]["input_covariance_rank"]=e["matrix_receipt"]["output_covariance_rank"]=rank
        o["endpoints"][i].update(covariance_exact=fmt(C),covariance_rank=rank,receipt_sha256=digest(e),relation=relation(S),rho_exact=None if undef else fmt(rho[i]),slack_exact=fmt(S),variance_exact=fmt(V))
    rel=[]
    if sl[0]<0:rel.append("below")
    if sl[0]<=0<=sl[1]:rel.append("equal")
    if sl[1]>0:rel.append("above")
    slope=2*k*k*u*v;cross=(rho[0]-sl[0]/slope) if slope and sl[0]<=0<=sl[1] else None
    o.update(correlation_defined=not undef,rho_interval_exact=None if undef else {"lower":fmt(rho[0]),"upper":fmt(rho[1])},difference_exact=fmt(d),k_exact=fmt(k),covariance_range_exact={"minimum":fmt(cov[0]),"maximum":fmt(cov[1])},variance_range_exact={"minimum":fmt(var[1]),"maximum":fmt(var[0])},slack_range_exact={"minimum":fmt(sl[0]),"maximum":fmt(sl[1])},possible_relations=rel,robust_relation=rel[0] if len(rel)==1 else "mixed",threshold_crossing_rho_exact=fmt(cross) if cross is not None else None,threshold_equality_everywhere=sl[0]==sl[1]==0,zero_variance_possible=var[1]==0,zero_variance_everywhere=var[0]==0)
    return o
class Port(unittest.TestCase):
    def check(self,o):
        p,n=both(o);self.assertEqual(p,n);self.assertEqual(p[0],0,p);r=json.loads(p[1])
        B=o["rho_interval_exact"];s0,s1=map(F,(o["slack_range_exact"]["minimum"],o["slack_range_exact"]["maximum"]))
        self.assertEqual(r["possible_relations"],o["possible_relations"]);self.assertEqual(r["threshold_crossing_rho_exact"],o["threshold_crossing_rho_exact"])
        if B is None or F(B["lower"])==F(B["upper"]):self.assertIsNone(r["relation_lengths_exact"])
        else:
            span=F(B["upper"])-F(B["lower"])
            if s0==s1:below=span if s0<0 else F(0);equal=span if s0==0 else F(0);above=span if s0>0 else F(0)
            else:
                below=max(F(0),min(span,-s0*span/(s1-s0)));above=span-below;equal=F(0)
            self.assertEqual(r["relation_lengths_exact"],{"below":fmt(below),"equal":fmt(equal),"above":fmt(above)})
        return r
    def refuse(self,q,e,raw=False):
        p,n=both(q,raw);self.assertEqual(p,n);self.assertEqual(p[0],2);self.assertEqual(json.loads(p[1]),{"error":e})
    def test_pinned_fixture(self):
        r=self.check(fixture());self.assertEqual(r["relation_lengths_exact"],{"below":"27/16","equal":"0/1","above":"5/16"})
    def test_independent_variants(self):
        rng=random.Random(1808)
        for _ in range(20):
            lo,hi=sorted(F(rng.randint(-10,10),10) for _ in range(2));self.check(variant(rng.randint(-40,40),rng.randint(-40,40),F(rng.randint(1,20),10),F(rng.randint(1,20),10),lo,hi,rng.randrange(5)))
    def test_singular_null_tie_and_big(self):
        for q in [variant(0,0,2,2,1,1,1),variant(1,0,0,0,None,None,2),variant(0,0,0,1,None,None,0),variant(0,0,1,1,-1,1,0),variant(10**30,10**30-1,10**20,10**20,-1,1,1)]:self.check(q)
    def test_tamper_and_refusal(self):
        o=fixture();o["threshold_crossing_rho_exact"]="1/2";self.refuse(o,"crossing_mismatch")
        o=fixture();o["slack_range_exact"]["maximum"]="4/1";self.refuse(o,"range_mismatch")
        o=fixture();o["endpoints"][0]["receipt_sha256"]="0"*64;self.refuse(o,"endpoint_digest_mismatch")
        o=fixture();o["zero_variance_possible"]=True;self.refuse(o,"relation_mismatch")
        o=fixture();o["rho_interval_exact"]["lower"]="2/1";self.refuse(o,"rho_invalid")
        o=fixture();o["endpoint_receipts"][0]["scope"]="µ";self.refuse(o,"nonascii_receipt")
        o=fixture();o["checks"]["endpoint_variance_exact"]=False;self.refuse(o,"checks_invalid")
        self.refuse('{"x":1,"x":2}',"duplicate_json_key",True)
        self.refuse('{"x":9007199254740992}',"invalid_request",True)
        self.refuse(r'{"x":"\ud800"}',"invalid_request",True)
if __name__=="__main__":unittest.main()
