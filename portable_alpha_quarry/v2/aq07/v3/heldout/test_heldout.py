"""Independent per-row heldout selection and unchanged policy evaluation oracle."""
import hashlib,json,os,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
def invoke(q,raw=False):
    src=os.environ.get("AQ07_HELDOUT_SOURCE")
    cmd=[sys.executable,"-c",src] if src else [sys.executable,str(Path(__file__).with_name("heldout.py"))]
    p=subprocess.run(cmd,input=(q if raw else json.dumps(q)).encode(),capture_output=True,timeout=20)
    return p.returncode,json.loads(p.stdout)
def cohort(prefix,rows):return [{"id":"syn_"+prefix+str(i),"probability":p,"event":y} for i,(p,y) in enumerate(rows)]
def req(a,b,policies=None,weights=(3,5,1),coverage=0.5):
    if policies is None:policies=[{"low":0.5,"high":0.5},{"low":0.25,"high":0.75},{"low":0,"high":None}]
    return {"schema":"aq07-heldout-policy-v1","selection":cohort("a",a),"holdout":cohort("b",b),"candidate_policies":policies,
        "selection_min_coverage":coverage,"loss":{"false_positive":weights[0],"false_negative":weights[1],"abstain":weights[2]}}
def val(x):return F(str(x)) if x is not None else F(2)
def rat(f):return str(f) if f is not None else None
def metrics(rows,policy,weights):
    n=len(rows);tn=tp=fn=fp=a0=a1=0
    lo,hi=val(policy["low"]),val(policy["high"]);fpw,fnw,abw=(F(str(weights[k])) for k in ("false_positive","false_negative","abstain"))
    for row in rows:
        p,y=F(str(row["probability"])),row["event"]
        if p<lo:
            if y:fn+=1
            else:tn+=1
        elif p>=hi:
            if y:tp+=1
            else:fp+=1
        elif y:a1+=1
        else:a0+=1
    covered=tn+tp+fn+fp;loss=fpw*fp+fnw*fn+abw*(a0+a1)
    return {"count":n,"tn":tn,"tp":tp,"fn":fn,"fp":fp,"abstain_event0":a0,"abstain_event1":a1,"covered":covered,
            "coverage":rat(F(covered,n)),"covered_error":rat(F(fn+fp,covered) if covered else None),"total_loss":rat(loss),
            "mean_loss":rat(loss/n)}
def oracle(q):
    pol=sorted(q["candidate_policies"],key=lambda p:(val(p["low"]),val(p["high"])))
    cand=[(p,metrics(q["selection"],p,q["loss"])) for p in pol]
    feasible=[(i,p,m) for i,(p,m) in enumerate(cand) if F(m["coverage"])>=F(str(q["selection_min_coverage"]))]
    if not feasible:return None
    win=min(feasible,key=lambda x:(F(x[2]["total_loss"]),val(x[1]["low"]),val(x[1]["high"])))
    return cand,win,metrics(q["holdout"],win[1],q["loss"])
class TestHeldout(unittest.TestCase):
    def compare(self,q):
        res=oracle(q);rc,o=invoke(q)
        if res is None:self.assertEqual((rc,o),(2,{"error":"no_feasible_selection_policy"}));return None
        self.assertEqual(rc,0,o);cand,win,hold=res
        self.assertEqual(o["selected_policy_index"],win[0])
        self.assertEqual(o["selection_metrics"],win[2]);self.assertEqual(o["holdout_metrics"],hold)
        self.assertEqual(o["holdout_policy_evaluations"],1)
        self.assertEqual(o["selection_candidates"],[{"policy":{"low":rat(val(p["low"])) if p["low"] is not None else None,"high":rat(val(p["high"])) if p["high"] is not None else None},"metrics":m,
            "coverage_feasible":F(m["coverage"])>=F(str(q["selection_min_coverage"]))} for p,m in cand])
        for k in ("coverage","covered_error","mean_loss"):
            self.assertEqual(o["holdout_minus_selection"][k],rat(F(hold[k])-F(win[2][k])) if hold[k] is not None and win[2][k] is not None else None)
        b=json.dumps(o["policy_lock"],sort_keys=True,separators=(",",":")).encode()
        self.assertEqual(o["policy_lock_sha256"],hashlib.sha256(b).hexdigest())
        return o
    def test_selection_and_holdout_no_optimization(self):
        q=req([(0.1,0),(.2,0),(.7,1),(.8,1)],[(.1,1),(.2,1),(.7,0),(.8,0)])
        out=self.compare(q);self.assertEqual(out["selection_metrics"]["total_loss"],"0")
        self.assertGreater(F(out["holdout_metrics"]["total_loss"]),0)
        q2=copy_q(q);q2["holdout"]=cohort("b",[(0.1,0),(.2,0),(.7,1),(.8,1)])
        other=self.compare(q2);self.assertEqual(other["policy_lock_sha256"],out["policy_lock_sha256"])
        self.assertEqual(other["selection_candidates"],out["selection_candidates"])
    def test_ties_and_domain_null(self):
        q=req([(0,0),(.5,0),(.5,1),(1,1)],[(0,1),(1,0)],policies=[{"low":None,"high":None},{"low":0,"high":None},{"low":.5,"high":.5}],weights=(0,0,0),coverage=0)
        o=self.compare(q);self.assertEqual(o["policy_lock"]["low"],"0");self.assertIsNone(o["policy_lock"]["high"])
        self.assertIsNone(o["selection_metrics"]["covered_error"]);self.assertIsNone(o["holdout_minus_selection"]["covered_error"])
    def test_numeric_lock_not_observed_cut(self):
        q=req([(0.2,0),(.8,1)],[(.25,1),(.5,0),(.75,1)],policies=[{"low":.3,"high":.7}])
        o=self.compare(q);self.assertEqual(o["holdout_metrics"]["covered"],2)
    def test_seeded_oracles(self):
        rng=random.Random(61216)
        for _ in range(22):
            rows=lambda:[(rng.choice([0,.05,.2,.5,.9,1]),rng.randrange(2)) for i in range(rng.randrange(1,20))]
            p=[{"low":0,"high":0},{"low":.2,"high":.9},{"low":.5,"high":.5},{"low":None,"high":None},{"low":.2,"high":None}]
            self.compare(req(rows(),rows(),p,tuple(rng.choice([0,.25,.5,2,7]) for i in range(3)),rng.choice([0,.2,.75,1])))
    def test_no_feasible_and_order_invariant(self):
        q=req([(0.5,1)],[(0.5,0)],[{"low":0,"high":None}],coverage=1)
        self.assertIsNone(self.compare(q))
        q=req([(0.1,0),(.7,1)],[(.5,1),(.9,0)]);a=self.compare(q)
        q["selection"].reverse();q["holdout"].reverse();q["candidate_policies"].reverse()
        self.assertEqual(invoke(q),(0,a))
    def test_boundary(self):
        # 128 fixed domain bands; two 10k-row cohorts, only one holdout eval.
        p=[{"low":i/128,"high":1} for i in range(128)]
        q=req([(i%16/16,i%2) for i in range(10000)],[(i%16/16,(i+1)%2) for i in range(10000)],p,coverage=0)
        rc,o=invoke(q);self.assertEqual(rc,0);self.assertEqual(len(o["selection_candidates"]),128);self.assertEqual(o["holdout_metrics"]["count"],10000)
        self.assertEqual(o["holdout_policy_evaluations"],1);self.assertEqual(o["selection_metrics"]["count"],10000)
        q["candidate_policies"].append({"low":1,"high":1});self.assertEqual(invoke(q),(2,{"error":"candidate_count"}))
        q["candidate_policies"].pop();q["holdout"].append({"id":"syn_extra","event":0,"probability":0});self.assertEqual(invoke(q),(2,{"error":"holdout_row_count"}))
    def test_id_overlap_duplicate_and_invalid(self):
        q=req([(0,0),(1,1)],[(.5,0)])
        for mutate,err in [(lambda x:x["holdout"][0].update(id="syn_a0"),"cohort_id_overlap"),
          (lambda x:x["selection"][1].update(id="syn_a0"),"selection_duplicate_id"),
          (lambda x:x["holdout"][0].update(id="personal@example.com"),"holdout_id"),
          (lambda x:x["holdout"][0].update(event=True),"holdout_event")]:
            r=copy_q(q);mutate(r);self.assertEqual(invoke(r),(2,{"error":err}))
    def test_policy_refusals_and_lexical(self):
        q=req([(0,0)],[(1,1)])
        for mutate,err in [(lambda x:x["candidate_policies"].append({"low":.5,"high":.5}),"duplicate_policy"),
          (lambda x:x["candidate_policies"][0].update(low=.9,high=.1),"policy_order"),
          (lambda x:x["candidate_policies"][0].update(low=True),"threshold_type"),
          (lambda x:x["loss"].update(abstain=-1),"loss_range"),
          (lambda x:x.update(selection_min_coverage=1.1),"coverage_range")]:
            c=copy_q(q);mutate(c);self.assertEqual(invoke(c),(2,{"error":err}))
        self.assertEqual(invoke('{"schema":"a","schema":"b"}',True),(2,{"error":"duplicate_json_key"}))
        self.assertEqual(invoke("x"*(4*1024*1024+1),True),(2,{"error":"input_limit"}))
def copy_q(q):return json.loads(json.dumps(q))
if __name__=="__main__":unittest.main()
