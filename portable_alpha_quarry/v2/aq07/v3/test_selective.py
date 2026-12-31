"""Actual CLI tests; independent row-by-row count/loss/frontier oracle."""
import json, os, random, subprocess, sys, unittest
from fractions import Fraction as F
from pathlib import Path

def invoke(q, raw=False):
    src=os.environ.get("AQ07_SOURCE")
    cmd=[sys.executable,"-c",src] if src is not None else [sys.executable,str(Path(__file__).with_name("selective.py"))]
    data=q if raw else json.dumps(q)
    p=subprocess.run(cmd,input=data.encode(),capture_output=True,timeout=20)
    return p.returncode,json.loads(p.stdout)
def request(rows, weights=(3,5,1)):
    return {"schema":"aq07-selective-v1","observations":[{"probability":p,"event":y} for p,y in rows],
            "loss":{"false_positive":weights[0],"false_negative":weights[1],"abstain":weights[2]}}
def rat(x): return str(x)
def oracle(rows,weights):
    rows=[(F(str(p)),y) for p,y in rows]
    ps=sorted({p for p,y in rows})
    w=list(map(lambda x:F(str(x)),weights));n=len(rows)
    result=[]
    for i in range(len(ps)+1):
        for j in range(i,len(ps)+1):
            tn=fp=fn=tp=ab0=ab1=0
            for p,y in rows:
                if i==len(ps) or p<ps[i]:
                    if y:fn+=1
                    else:tn+=1
                elif j<len(ps) and p>=ps[j]:
                    if y:tp+=1
                    else:fp+=1
                elif y:ab1+=1
                else:ab0+=1
            covered=tn+fp+fn+tp
            total=fp*w[0]+fn*w[1]+(ab0+ab1)*w[2]
            result.append({"negative_cut":i,"positive_cut":j,"tn":tn,"fp":fp,"fn":fn,"tp":tp,
                "abstain_event0":ab0,"abstain_event1":ab1,"covered":covered,
                "coverage":rat(F(covered,n)),"covered_error":rat(F(fp+fn,covered)) if covered else None,
                "total_loss":rat(total),"mean_loss":rat(total/n)})
    # Direct quadratic dominance, independent of candidate grouping/prefix/frontier implementation.
    frontier=[k for k,p in enumerate(result) if not any(
        q["covered"]>=p["covered"] and F(q["total_loss"])<=F(p["total_loss"]) and
        (q["covered"]>p["covered"] or F(q["total_loss"])<F(p["total_loss"])) for q in result)]
    return result,frontier
class TestSelective(unittest.TestCase):
    def compare(self, rows,weights=(3,5,1)):
        rc,out=invoke(request(rows,weights))
        self.assertEqual(rc,0)
        expected,fr=oracle(rows,weights)
        self.assertEqual(out["policies"],expected)
        self.assertEqual(out["frontier_policy_indices"],fr)
        self.assertEqual(out["raw_brier"],rat(sum((F(str(p))-y)**2 for p,y in rows)/len(rows)))
        self.assertEqual(out["cuts"],[rat(p) for p in sorted({F(str(p)) for p,y in rows})]+[None])
        self.assertEqual(out["policy_count"],len(expected))
        return out
    def test_ties_and_endpoints(self):
        out=self.compare([(0,0),(0,1),(0.5,0),(0.5,1),(1,1)])
        a=out["policies"][3]
        self.assertEqual(a["covered"],0)
        self.assertIsNone(a["covered_error"])
        self.assertEqual(a["total_loss"],"5")
    def test_single_tie_and_zero_weights(self):
        out=self.compare([(0.5,0),(0.5,1)],(0,0,0))
        self.assertEqual(out["frontier_policy_indices"],[0,2])
        self.assertEqual(out["policy_count"],3)
    def test_decimal_cost_and_seeded_oracle(self):
        rng=random.Random(7341)
        for _ in range(25):
            rows=[(rng.choice([0,.1,.25,.5,.9,1]),rng.randrange(2)) for i in range(rng.randrange(1,26))]
            self.compare(rows,tuple(rng.choice([0,.1,.2,1,3]) for i in range(3)))
    def test_deterministic_permutation(self):
        rows=[(.8,0),(.1,0),(.8,1),(.1,1)]
        self.assertEqual(invoke(request(rows)),invoke(request(list(reversed(rows)))))
    def test_max_distinct_and_rows(self):
        # 64 distinct ties and 10k rows; count only, validate every policy identity, no quadratic independent oracle at maximum.
        rc,out=invoke(request([(i%64/64,i%2) for i in range(10000)]))
        self.assertEqual(rc,0)
        self.assertEqual(out["policy_count"],65*66//2)
        for p in out["policies"]:
            self.assertEqual(sum(p[k] for k in ("tn","fp","fn","tp","abstain_event0","abstain_event1")),10000)
        self.assertEqual(invoke(request([(i/128,0) for i in range(65)])),(2,{"error":"distinct_limit"}))
        self.assertEqual(invoke(request([(0,0)]*10001)),(2,{"error":"row_count"}))
    def test_schema_and_invalid_values(self):
        for q,error in [(request([]),"row_count"),(request([(True,0)]),"probability_type"),(request([(1.1,0)]),"probability_range"),
          (request([(.5,True)]),"event_invalid"),(request([(.5,0)],(-1,0,1)),"loss_range"),
          (request([(.5,0)],(False,1,1)),"loss_type"),(request([(.5,0)],(10**10,1,1)),"loss_range")]:
            self.assertEqual(invoke(q),(2,{"error":error}))
        q=request([(.5,0)]);q["extra"]=1
        self.assertEqual(invoke(q),(2,{"error":"request_schema"}))
    def test_lexical_and_precision_refusals(self):
        self.assertEqual(invoke('{"schema":"x","schema":"y"}',True),(2,{"error":"duplicate_json_key"}))
        q=json.dumps(request([(.5,0)]))
        self.assertEqual(invoke(q.replace("0.5","NaN"),True),(2,{"error":"nonfinite"}))
        self.assertEqual(invoke(q.replace("0.5","0.1234567890123456789012345"),True),(2,{"error":"probability_precision_limit"}))
        self.assertEqual(invoke("x"*(2*1024*1024+1),True),(2,{"error":"input_limit"}))
    def test_calibration_receipt_handoff(self):
        rows=[(.1,0),(.4,1),(.7,1),(.7,0),(1,1)]
        out=self.compare(rows)
        # Exact V2 synthetic calibration example expected (computed independently above).
        self.assertEqual(out["raw_brier"],"19/100")
        self.assertEqual(out["scope"],"synthetic_retrospective_empirical_sample_only")
        self.assertEqual(out["schema"],"aq07-selective-result-v1")
if __name__=="__main__": unittest.main()
