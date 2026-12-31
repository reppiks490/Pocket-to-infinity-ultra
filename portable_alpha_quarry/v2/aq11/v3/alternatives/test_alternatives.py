"""Actual fixed CLI and separate Decimal oracle for caller-supplied alternatives."""
import copy,decimal,hashlib,itertools,json,random,subprocess,sys,unittest
from pathlib import Path
D=decimal.Decimal
CLI_COUNT=0
def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def request(rows,controls,mode="half_even",scale=2,link=None,unit="credits"):
    return {"inventory":{"rows":rows,"rounding":mode,"amount_scale":scale,"value_unit":unit},"controls":controls,"round_at":"aggregate","aq10_link":link}
def row(k,q,p,a,u="pcs"):return {"key":k,"unit":u,"quantity":q,"unit_price":p,"amount":a}
def ctrl(k,v,u="pcs"):return {"key":k,"unit":u,"total":v}
def candidate(b,id,i,value):
    r=b["inventory"]["rows"][i];return {"id":id,"index":i,"original_row_sha256":sha(r),"original_amount":r["amount"],"new_amount":value}
def req(b,alts):return {"operation":"compare_alternatives","baseline":b,"baseline_sha256":sha(b),"alternatives":alts}
def invoke(req,raw=None):
    global CLI_COUNT
    CLI_COUNT+=1
    cmd=[sys.executable,"-B"]+(["-c",CLI_CODE] if "CLI_CODE" in globals() else [str(Path(__file__).with_name("alternatives.py"))])
    p=subprocess.run(cmd,input=raw if raw is not None else json.dumps(req),text=True,capture_output=True,timeout=30)
    if p.stderr:raise AssertionError(p.stderr)
    return p.returncode,json.loads(p.stdout)
def run(r):
    rc,out=invoke(r);assert rc==0,(rc,out);return out
class AlternativeTests(unittest.TestCase):
    def test_offsetting_errors_all_ties(self):
        b=request([row(["x"],"1","2","3"),row(["x"],"1","2","1")],[ctrl(["x"],"4")])
        alts=[candidate(b,"a",0,"2"),candidate(b,"a2",0,"2.00"),candidate(b,"wrong",0,"3.01"),candidate(b,"b",1,"2")]
        r=run(req(b,alts))
        self.assertEqual(r["baseline_status"],"review_required");self.assertEqual(r["baseline_controls_status"],"pass")
        self.assertEqual(r["evaluated_combinations"],8);self.assertEqual(r["balanced_count"],2)
        self.assertEqual(r["minimum_changed_row_count"],2)
        self.assertEqual(r["minimum_ties"],[["a","b"],["a2","b"]]);self.assertEqual(r["minimum_distinct_numeric_patterns"],1)
        self.assertFalse(r["applied"]);self.assertIsNone(r["selected_alternative"])
        self.assertEqual(b["inventory"]["rows"][0]["amount"],"3")
    def test_already_balanced_and_empty(self):
        b=request([row(["x"],"1","2","2")],[ctrl(["x"],"2")])
        r=run(req(b,[candidate(b,"a",0,"3")]))
        self.assertEqual(r["minimum_changed_row_count"],0);self.assertEqual(r["minimum_ties"],[[]])
        r=run(req(b,[]));self.assertEqual(r["evaluated_combinations"],1);self.assertEqual(r["balanced_count"],1)
    def test_missing_control_mixed_units_never_balanced(self):
        b=request([row(["x"],"1","2","1"),row(["x"],"1","3","2","kg")],[ctrl(["x"],"2")])
        r=run(req(b,[candidate(b,"a",0,"2"),candidate(b,"b",1,"3")]))
        self.assertEqual(r["balanced_count"],0);self.assertIsNone(r["minimum_changed_row_count"]);self.assertEqual(r["minimum_ties"],[])
        self.assertEqual(r["evaluated_combinations"],4)
    def test_all_candidates_validated_stale_or_overlap_refused(self):
        b=request([row(["x"],"1","2","3")],[ctrl(["x"],"2")]);a=candidate(b,"a",0,"2")
        r=req(b,[a]);bad=copy.deepcopy(r);bad["baseline_sha256"]="0"*64;self.assertEqual(invoke(bad)[0],2)
        for field,value in (("original_row_sha256","0"*64),("original_amount","3.00"),("new_amount","3.00"),("new_amount","2.001"),("index",True),("index",1),("id","!")):
            z=copy.deepcopy(a);z["id"]="z";z[field]=value
            self.assertEqual(invoke(req(b,[a,z]))[0],2)
        z=copy.deepcopy(a);z["new_amount"]="1";self.assertEqual(invoke(req(b,[a,z]))[0],2)
        z=copy.deepcopy(a);z["id"]="z";self.assertEqual(invoke(req(b,[a,z]))[0],2)
        self.assertEqual(invoke(None,raw='{"operation":"compare_alternatives","operation":"compare_alternatives"}')[0],2)
    def test_generated_independent_decimal_group_oracle(self):
        rng=random.Random(1106)
        for _ in range(20):
            n=rng.randrange(1,5);rows=[];expected=[];original=[];g=[]
            mode=rng.choice(["half_even","half_up"]);qmode=decimal.ROUND_HALF_EVEN if mode=="half_even" else decimal.ROUND_HALF_UP
            for i in range(n):
                qty=D(rng.randrange(-10,11))/D(10);price=D(rng.randrange(0,50))/D(100)
                e=(qty*price).quantize(D(".01"),rounding=qmode);o=e+D(rng.choice([-2,-1,1,2]))/100
                group=rng.choice([True,1]);g.append(type(group).__name__);expected.append(e);original.append(o)
                rows.append(row([group],str(qty),str(price),str(o)))
            totals={k:sum((v for i,v in enumerate(expected) if g[i]==k),D(0)) for k in set(g)}
            controls=[ctrl([True if k=="bool" else 1],str(v)) for k,v in sorted(totals.items())]
            b=request(rows,controls,mode=mode);alts=[]
            for i,e in enumerate(expected):
                alts.append(candidate(b,"good"+str(i),i,str(e)))
                bad=e+D("0.05")
                alts.append(candidate(b,"bad"+str(i),i,str(bad)))
            actual=run(req(b,alts));balanced=set()
            for choice in itertools.product(range(3),repeat=n):
                vals=[original[i] if c==0 else expected[i] if c==1 else expected[i]+D(".05") for i,c in enumerate(choice)]
                group_sums={k:sum((v for i,v in enumerate(vals) if g[i]==k),D(0)) for k in set(g)}
                if vals==expected and group_sums==totals:balanced.add(tuple(("good" if c==1 else "bad")+str(i) for i,c in enumerate(choice) if c))
            self.assertEqual(actual["balanced_count"],len(balanced))
            self.assertEqual({tuple(v["selected_ids"]) for v in actual["combinations"] if v["balanced"]},balanced)
    def test_aq10_link_stays_exact(self):
        assumption={"title":"Synthetic fixed","quantities":[2],"unit_cost_cents":[3],"batches":[2],"fixed_cost_cents":1}
        receipt={"assumptions":assumption,"rows":[{"scenario":1,"quantity_per_batch":2,"unit_cost_cents":3,"batches":2,"fixed_cost_cents":1,"total_units":4,"variable_cost_cents":12,"total_cost_cents":13}],"scenario_count":1,"cost_unit":"integer cents"}
        link={"receipt":receipt,"scenario":1,"key":["x"],"unit":"pcs","component":"variable_cost_cents"}
        b=request([row(["x"],"2","3","7"),row(["x"],"2","3","5")],[ctrl(["x"],"12")],scale=0,unit="cents",link=link)
        r=run(req(b,[candidate(b,"a",0,"6"),candidate(b,"b",1,"6")]))
        self.assertEqual(r["balanced_count"],1);self.assertEqual(r["minimum_ties"],[["a","b"]])
        self.assertEqual(r["baseline_aq10_link"]["declared_control_cents"],12)
        bad=copy.deepcopy(b);bad["aq10_link"]["receipt"]["rows"][0]["variable_cost_cents"]=11
        self.assertEqual(invoke(req(bad,[]))[0],2)
    def test_order_stability_and_work_bound(self):
        b=request([row(["x"],"1","1","0"),row(["x"],"1","1","0")],[ctrl(["x"],"2")])
        alts=[candidate(b,"z",0,"1"),candidate(b,"a",0,"1.0"),candidate(b,"b",1,"1")]
        self.assertEqual(run(req(b,alts)),run(req(b,list(reversed(alts)))))
        b=request([row(["x"],"1","1","0") for i in range(65)],[ctrl(["x"],"65")])
        self.assertEqual(invoke(req(b,[candidate(b,"a"+str(i),i,"1") for i in range(8)]))[1]["error"],"combination_limit")
    def test_combination_boundary(self):
        b=request([row(["x"],"1","1","0") for i in range(8)],[ctrl(["x"],"8")])
        alts=[candidate(b,"a"+str(i),i,"1") for i in range(8)]
        r=run(req(b,alts));self.assertEqual(r["evaluated_combinations"],256);self.assertEqual(r["balanced_count"],1)
        b=request([row(["x"],"1","1","0") for i in range(9)],[ctrl(["x"],"9")])
        self.assertEqual(invoke(req(b,[candidate(b,"a"+str(i),i,"1") for i in range(9)]))[0],2)
if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(AlternativeTests)
    outcome=unittest.TextTestRunner(verbosity=2).run(suite)
    print("CLI_INVOCATIONS",CLI_COUNT);sys.exit(not outcome.wasSuccessful())
