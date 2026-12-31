"""Actual CLI and independent exact per-row locked-policy loss-profile oracles."""
import hashlib,json,os,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
def get_sources():
    if "AQ07C_SOURCES" in os.environ:return json.loads(os.environ["AQ07C_SOURCES"])
    return {n:Path(__file__).with_name(n+".py").read_text() for n in ("heldout_pinned","locked_profiles")}
SRC=get_sources()
assert hashlib.sha256(SRC["heldout_pinned"].encode()).hexdigest()=="c9f10464dff26a00c48260ace364f295ae3eddc5f7bc18a708cdea38700475c4"
BOOT="import os,json,sys,types\ns=json.loads(os.environ['AQ07C_SOURCES']);m=types.ModuleType('heldout_pinned');sys.modules['heldout_pinned']=m;exec(compile(s['heldout_pinned'],'heldout_pinned.py','exec'),m.__dict__);exec(compile(s['locked_profiles'],'locked_profiles.py','exec'))"
def invoke(q,raw=False):
    cmd=[sys.executable,"-c",BOOT] if "AQ07C_SOURCES" in os.environ else [sys.executable,str(Path(__file__).with_name("locked_profiles.py"))]
    p=subprocess.run(cmd,input=(q if raw else json.dumps(q)).encode(),env=dict(os.environ,AQ07C_SOURCES=json.dumps(SRC)),capture_output=True,timeout=20)
    return p.returncode,json.loads(p.stdout)
def cohort(prefix,rows):return [{"id":"syn_"+prefix+str(i),"probability":p,"event":y} for i,(p,y) in enumerate(rows)]
def profile(name,w=(3,5,1),unit="synthetic_loss"):
    return {"id":name,"loss_unit":unit,"loss":dict(zip(("false_positive","false_negative","abstain"),w))}
def req(a,b,profiles=None,p=None,w=(3,5,1),mincov=.5):
    return {"schema":"aq07-locked-loss-profiles-v1","loss_unit":"synthetic_loss",
        "heldout_request":{"schema":"aq07-heldout-policy-v1","selection":cohort("a",a),"holdout":cohort("b",b),
          "candidate_policies":p if p is not None else [{"low":.5,"high":.5},{"low":.25,"high":.75},{"low":0,"high":None}],
          "selection_min_coverage":mincov,"loss":dict(zip(("false_positive","false_negative","abstain"),w))},
        "profiles":profiles if profiles is not None else [profile("low",(1,2,.5)),profile("high",(5,7,0))]}
def val(x):return F(str(x)) if x is not None else F(2)
def count(rows,p):
    lo,hi=val(p["low"]),val(p["high"])
    v={"false_positive":0,"false_negative":0,"abstain":0}
    for row in rows:
        x,y=F(str(row["probability"])),row["event"]
        if x<lo:v["false_negative"]+=y
        elif x>=hi:v["false_positive"]+=1-y
        else:v["abstain"]+=1
    return v
def decomposition(rows,p,w):
    n=len(rows);c=count(rows,p);terms={}
    for k in c:
        value=F(str(w[k]));loss=c[k]*value
        terms[k]={"count":c[k],"weight":str(value),"total":str(loss),"mean":str(loss/n)}
    total=sum(F(t["total"]) for t in terms.values())
    return {"count":n,"terms":terms,"total_loss":str(total),"mean_loss":str(total/n)}
def oracle(q):
    x=q["heldout_request"];a,b=x["selection"],x["holdout"];w=x["loss"]
    candidates=[]
    for p in x["candidate_policies"]:
        c=count(a,p);cov=1-F(c["abstain"],len(a))
        if cov>=F(str(x["selection_min_coverage"])):
            candidates.append((F(decomposition(a,p,w)["total_loss"]),val(p["low"]),val(p["high"]),p))
    if not candidates:return None
    best=min(candidates,key=lambda x:x[:3])[3]
    return best,{v["id"]:(decomposition(a,best,v["loss"]),decomposition(b,best,v["loss"])) for v in q["profiles"]}
class Tests(unittest.TestCase):
    def compare(self,q):
        val=oracle(q);rc,o=invoke(q)
        if val is None:self.assertEqual(rc,2);return None
        self.assertEqual(rc,0,o);p,results=val
        self.assertEqual(o["locked_receipt"]["policy_lock"]["low"],None if p["low"] is None else str(F(str(p["low"]))))
        self.assertEqual(o["locked_receipt"]["policy_lock"]["high"],None if p["high"] is None else str(F(str(p["high"]))))
        self.assertEqual(o["locked_policy_selection_invocations"],1);self.assertEqual(o["alternative_policy_selections"],0)
        self.assertEqual(o["locked_receipt"]["holdout_policy_evaluations"],1)
        for z in o["profiles"]:
            a,b=results[z["id"]];self.assertEqual(z["selection"],a);self.assertEqual(z["holdout"],b)
            delta={k:str(F(b["terms"][k]["mean"])-F(a["terms"][k]["mean"])) for k in a["terms"]}
            self.assertEqual(z["holdout_minus_selection"],{"mean_loss":str(F(b["mean_loss"])-F(a["mean_loss"])),"mean_contributions":delta})
        for key,values in (("selection_mean_loss",{i:F(a["mean_loss"]) for i,(a,b) in results.items()}),
             ("holdout_mean_loss",{i:F(b["mean_loss"]) for i,(a,b) in results.items()}),
             ("holdout_minus_selection_mean_loss",{i:F(b["mean_loss"])-F(a["mean_loss"]) for i,(a,b) in results.items()})):
            lo=min(values.values());hi=max(values.values());self.assertEqual(o["finite_profile_ranges"][key],{"minimum":str(lo),"maximum":str(hi),"minimum_profile_ids":sorted(i for i,v in values.items() if v==lo),"maximum_profile_ids":sorted(i for i,v in values.items() if v==hi)})
        return o
    def test_fixed_policy_profiles(self):
        q=req([(.1,0),(.2,0),(.8,1),(.9,1)],[(.1,1),(.2,1),(.8,0),(.9,0)])
        o=self.compare(q);q["profiles"]=[profile("other",(9,1,10)),profile("zero",(0,0,0))]
        b=self.compare(q);self.assertEqual(o["locked_receipt"],b["locked_receipt"])
    def test_abstention_and_all_ties(self):
        q=req([(.5,0),(.5,1)],[(.8,1)],profiles=[profile("a",(0,0,1)),profile("b",(5,6,1))],p=[{"low":0,"high":None}],mincov=0)
        o=self.compare(q);self.assertEqual(o["locked_receipt"]["holdout_metrics"]["covered_error"],None)
        self.assertEqual(o["finite_profile_ranges"]["holdout_mean_loss"]["minimum_profile_ids"],["a","b"])
    def test_seeded_oracle(self):
        rng=random.Random(706)
        for _ in range(24):
            rows=lambda:[(rng.choice([0,.25,.5,.7,1]),rng.randrange(2)) for i in range(rng.randrange(1,20))]
            ps=[profile("p"+str(i),tuple(rng.choice([0,.25,1,4]) for k in range(3))) for i in range(rng.randrange(2,6))]
            self.compare(req(rows(),rows(),ps,mincov=rng.choice([0,.5,1])))
    def test_boundaries(self):
        q=req([(i%16/16,i%2) for i in range(10000)],[(i%16/16,(i+1)%2) for i in range(10000)],profiles=[profile("p"+str(i),(i,1,0)) for i in range(16)])
        rc,o=invoke(q);self.assertEqual(rc,0,o);self.assertEqual(len(o["profiles"]),16);self.assertEqual(o["profiles"][0]["holdout"]["count"],10000)
        q["profiles"].append(profile("overflow"));self.assertEqual(invoke(q),(2,{"error":"profile_count"}))
    def test_unit_and_profile_refusal(self):
        q=req([(0,0),(1,1)],[(.5,1)])
        for mutate,err in [(lambda x:x["profiles"][0].update(loss_unit="other"),"loss_unit_mismatch"),
           (lambda x:x["profiles"][0].update(id=x["profiles"][1]["id"]),"duplicate_profile_id"),
           (lambda x:x["profiles"][0]["loss"].update(abstain=-1),"loss_range"),
           (lambda x:x["profiles"][0]["loss"].update(abstain=True),"loss_type"),
           (lambda x:x["profiles"][0].update(id="bad@example.com"),"profile_id"),
           (lambda x:x.update(profiles=[x["profiles"][0]]),"profile_count")]:
            c=json.loads(json.dumps(q));mutate(c);self.assertEqual(invoke(c),(2,{"error":err}))
    def test_prior_refusal(self):
        q=req([(0,0)],[(.5,1)]);q["heldout_request"]["holdout"][0]["id"]="syn_a0"
        self.assertEqual(invoke(q),(2,{"error":"cohort_id_overlap"}))
        q=req([(.5,1)],[(.5,0)],p=[{"low":0,"high":None}],mincov=1);self.assertIsNone(self.compare(q))
    def test_order_and_lexical(self):
        q=req([(0,0),(1,1)],[(.5,1)]);rc,o=invoke(q);self.assertEqual(rc,0)
        q["profiles"].reverse();self.assertEqual(invoke(q),(0,o))
        self.assertEqual(invoke('{"schema":"a","schema":"b"}',True),(2,{"error":"duplicate_json_key"}))
        self.assertEqual(invoke("x"*(4*1024*1024+1),True),(2,{"error":"input_limit"}))
if __name__=="__main__":unittest.main()
