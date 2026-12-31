import hashlib,json,pathlib,random,subprocess,sys,unittest
from fractions import Fraction as F
HERE=pathlib.Path(__file__).resolve().parent
IN_MEMORY="SOURCE" in globals()
if not IN_MEMORY:SOURCE=(HERE/"paired.py").read_text()
if "DEP_BYTES" not in globals():DEP_BYTES=(HERE/"calibration_pinned.py").read_bytes()
assert hashlib.sha256(DEP_BYTES).hexdigest()=="f45bc4a3cccbf4b2404878cdfa5f1ec0d93e02b54f96c5dad9bddfa2f9779890"
def run(req,dep=DEP_BYTES):
    raw=req if isinstance(req,bytes) else json.dumps(req).encode()
    cmd=[sys.executable,"-I","-B"]
    cmd += ["-c","CALIBRATION_BYTES="+repr(dep)+"\n"+SOURCE] if IN_MEMORY or dep!=DEP_BYTES else [str(HERE/"paired.py")]
    p=subprocess.run(cmd,input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15)
    assert not p.stderr,p.stderr
    return p.returncode,json.loads(p.stdout)
def request(rows,edges=None,empty="include"):
    return {"edges":[0,.5,1] if edges is None else edges,"empty_bins":empty,
            "observations":[{"candidate":c,"baseline":b,"event":y} for c,b,y in rows]}
class Tests(unittest.TestCase):
    def test_exact(self):
        rc,r=run(request([(.1,.4,0),(.4,.2,1),(.3,.3,0)]));self.assertEqual(rc,0)
        self.assertEqual(r["candidate_raw_brier"],"23/150");self.assertEqual(r["baseline_raw_brier"],"89/300")
        self.assertEqual(r["candidate_minus_baseline"],"-43/300")
        self.assertEqual(r["brier_skill_vs_baseline"],"43/89")
        self.assertEqual(r["paired_loss_counts"],{"candidate_lower_loss":2,"equal_loss":1,"candidate_higher_loss":0})
        self.assertEqual(r["grouped_change_attribution"]["uncertainty_change"],"0")
    def test_baseline_zero(self):
        for c in (0,.4):
            rc,r=run(request([(c,0,0),(1,1,1)]));self.assertEqual(rc,0)
            self.assertEqual(r["baseline_raw_brier"],"0")
            self.assertIsNone(r["brier_skill_vs_baseline"])
            self.assertEqual(r["skill_undefined_reason"],"zero_baseline_brier")
    def test_negative_skill_and_identical(self):
        rc,r=run(request([(.9,.2,0),(.1,.8,1)]));self.assertEqual(rc,0)
        self.assertLess(F(r["brier_skill_vs_baseline"]),0)
        self.assertEqual(r["paired_loss_counts"]["candidate_higher_loss"],2)
        rc,r=run(request([(.2,.2,0),(.8,.8,1)]));self.assertEqual(rc,0)
        self.assertEqual(r["brier_skill_vs_baseline"],"0");self.assertEqual(r["paired_loss_counts"]["equal_loss"],2)
    def test_bins_and_empty_policy(self):
        q=[(0,.5,0),(.5,1,1),(1,1,1)]
        rc,r=run(request(q));self.assertEqual(rc,0)
        self.assertEqual([b["count"] for b in r["candidate"]["bins"]],[1,2])
        self.assertEqual([b["count"] for b in r["baseline"]["bins"]],[0,3])
        self.assertEqual(run(request(q,empty="reject")),(2,{"error":"baseline:empty_bin"}))
        self.assertEqual(len(run(request(q,empty="omit"))[1]["baseline"]["bins"]),1)
    def test_refusals(self):
        for q,why in [(request([]),"row_count"),(request([(True,.1,0)]),"candidate:probability_type"),
                      (request([(.1,2,1)]),"baseline:probability_range"),
                      (request([(.2,.3,True)]),"event_invalid"),(request([(.3,.2,0)],edges=[0,.5,.5,1]),"candidate:edge_order"),
                      ({"edges":[0,1],"empty_bins":"include","observations":[{"candidate":0,"event":0}]},"paired_observation_schema"),
                      (request([(0,0,0)]*10001),"row_count")]:
            self.assertEqual(run(q),(2,{"error":why}))
        self.assertEqual(run(b'{"a":1,"a":2}'),(2,{"error":"duplicate_json_key"}))
        self.assertEqual(run(b" "*(2*1024*1024+1)),(2,{"error":"input_limit"}))
        self.assertEqual(run(request([(0,0,0)]),dep=DEP_BYTES+b"x"),(2,{"error":"dependency_pin_mismatch"}))
    def test_oracle(self):
        rng=random.Random(812)
        for _ in range(24):
            values=[0,.1,.2,.5,.7,.9,1]
            raw=[(rng.choice(values),rng.choice(values),rng.randrange(2)) for i in range(rng.randrange(1,45))]
            e=[0,.2,.5,1]
            rc,r=run(request(raw,e));self.assertEqual(rc,0)
            rows=[(F(str(c)),F(str(b)),y) for c,b,y in raw]
            n=len(rows);rate=F(sum(y for c,b,y in rows),n)
            losses=[((c-y)**2,(b-y)**2) for c,b,y in rows]
            cand=sum(c for c,b in losses)/n;base=sum(b for c,b in losses)/n
            self.assertEqual(F(r["candidate_raw_brier"]),cand);self.assertEqual(F(r["baseline_raw_brier"]),base)
            self.assertEqual(F(r["candidate_minus_baseline"]),cand-base)
            self.assertEqual(r["paired_loss_counts"],{"candidate_lower_loss":sum(c<b for c,b in losses),"equal_loss":sum(c==b for c,b in losses),"candidate_higher_loss":sum(c>b for c,b in losses)})
            def decomp(side):
                edges=list(map(lambda v:F(str(v)),e));rel=F();res=F();meanloss=F()
                for lo,hi in zip(edges,edges[1:]):
                    items=[(row[side],row[2]) for row in rows if lo<=row[side]<hi or hi==1 and row[side]==1]
                    if not items:continue
                    k=len(items);p=sum(p for p,y in items)/k;o=F(sum(y for p,y in items),k)
                    rel+=F(k,n)*(p-o)**2;res+=F(k,n)*(o-rate)**2
                    meanloss+=sum((p-y)**2 for _,y in items)/n
                return rel,res,meanloss
            cr,cs,cg=decomp(0);br,bs,bg=decomp(1);a=r["grouped_change_attribution"]
            self.assertEqual(F(a["reliability_change"]),cr-br)
            self.assertEqual(F(a["negative_resolution_change"]),bs-cs)
            self.assertEqual(F(a["residual_change"]),(cand-cg)-(base-bg))
            self.assertEqual(a["uncertainty_change"],"0")
            self.assertEqual(r["exact_probability_change_attribution"]["residual_change"],"0")
            self.assertEqual(F(r["brier_skill_vs_baseline"]) if base else None,1-cand/base if base else None)
if __name__=="__main__":unittest.main()
