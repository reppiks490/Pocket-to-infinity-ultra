"""Actual fixed CLI tests, independent brute-force small perturbation controls."""
import copy,hashlib,itertools,json,random,subprocess,sys,unittest
from pathlib import Path
CLI_COUNT=0
def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def cert(p,cols,y,b):
    return {"schema":"aq06.integer-primal-dual.v1","problem_sha256":sha(p),"columns":cols,"row_potentials":y,"resource_multipliers":b,"declared_cost":sum(p["costs"][i][j] for i,j in enumerate(cols))}
def scenario(p,c,id,edits):
    return {"id":id,"baseline_problem_sha256":sha(p),"baseline_certificate_sha256":sha(c),"changes":[{"row":i,"column":j,"old_cost":p["costs"][i][j],"new_cost":v} for i,j,v in edits]}
def req(p,c,ss):return {"operation":"cost_sensitivity","problem":p,"certificate":c,"scenarios":ss}
def invoke(req,raw=None):
    global CLI_COUNT
    CLI_COUNT+=1
    cmd=[sys.executable,"-B"]+(["-c",CLI_CODE] if "CLI_CODE" in globals() else [str(Path(__file__).with_name("cost_sensitivity.py"))])
    p=subprocess.run(cmd,input=raw if raw is not None else json.dumps(req),text=True,capture_output=True,timeout=15)
    if p.stderr:raise AssertionError(p.stderr)
    return p.returncode,json.loads(p.stdout)
def run(r):
    rc,o=invoke(r);assert rc==0,(rc,o);return o
def oracle(p):
    a,c=p["costs"],p["capacities"];vals=[]
    for cols in itertools.product(range(len(c)),repeat=len(a)):
        if any(cols.count(j)>cap for j,cap in enumerate(c)):continue
        if any(a[i][j] is None for i,j in enumerate(cols)):continue
        vals.append((sum(a[i][j] for i,j in enumerate(cols)),cols))
    return sorted(vals)
def base():
    p={"costs":[[-5,-2,None],[-4,0,-1]],"capacities":[1,1,1]}
    c=cert(p,[1,0],[-2,-1],[-3,0,0]);return p,c
class SensitivityTests(unittest.TestCase):
    def test_retained_and_invalid_not_suboptimal(self):
        p,c=base();ss=[scenario(p,c,"raise_unselected",[(0,0,-4)]),scenario(p,c,"decrease_selected",[(0,1,-3)])]
        o=run(req(p,c,ss));a,b=o["scenarios"]
        self.assertEqual(a["proof_status"],"retained_optimality");self.assertEqual(a["primal_objective"],-6)
        self.assertEqual(a["changes"][0]["old_slack"],0);self.assertEqual(a["changes"][0]["new_slack"],1)
        self.assertEqual(b["proof_status"],"candidate_certificate_invalid");self.assertEqual(b["primal_objective"],-7)
        self.assertFalse(b["candidate_dual_feasible"]);self.assertIsNone(b["certified_lower_bound"])
        q=copy.deepcopy(p);q["costs"][0][1]=-3
        self.assertEqual(oracle(q)[0],(-7,(1,0)))
        self.assertFalse(b["suboptimality_proven"])
    def test_edge_allowed_transitions(self):
        p,c=base();ss=[scenario(p,c,"remove_unselected",[(0,0,None)]),scenario(p,c,"new_allowed",[(0,2,-2)]),
                       scenario(p,c,"bad_new_allowed",[(0,2,-3)]),scenario(p,c,"remove_selected",[(0,1,None)])]
        a,b,d,e=run(req(p,c,ss))["scenarios"]
        self.assertEqual(a["proof_status"],"retained_optimality");self.assertEqual(a["changes"][0]["transition"],"allowed_to_forbidden")
        self.assertEqual(b["proof_status"],"retained_optimality");self.assertEqual(b["changes"][0]["new_slack"],0)
        self.assertEqual(d["proof_status"],"candidate_certificate_invalid");self.assertEqual(d["dual_violations"],[{"row":0,"column":2,"slack":-1}])
        self.assertEqual(e["proof_status"],"fixed_assignment_infeasible");self.assertIsNone(e["primal_objective"])
        self.assertFalse(e["problem_infeasibility_proven"])
    def test_valid_lower_bound_not_optimal_proof(self):
        p={"costs":[[2,None],[None,4]],"capacities":[1,1]};c=cert(p,[0,1],[2,4],[0,0])
        r=run(req(p,c,[scenario(p,c,"raise",[(0,0,3)])]))["scenarios"][0]
        self.assertTrue(r["candidate_dual_feasible"]);self.assertEqual(r["certified_lower_bound"],6)
        self.assertEqual(r["primal_objective"],7);self.assertEqual(r["duality_gap_if_both_feasible"],1)
        self.assertEqual(r["proof_status"],"candidate_certificate_invalid")
        q=copy.deepcopy(p);q["costs"][0][0]=3
        self.assertEqual(oracle(q),[(7,(0,1))]);self.assertFalse(r["suboptimality_proven"])
    def test_equal_objective_can_still_invalidate(self):
        p,c=base()
        r=run(req(p,c,[scenario(p,c,"offset",[(0,1,-1),(1,0,-5)])]))["scenarios"][0]
        self.assertEqual(r["primal_objective"],-6);self.assertEqual(r["candidate_dual_objective"],-6)
        self.assertFalse(r["candidate_dual_feasible"]);self.assertEqual(r["proof_status"],"candidate_certificate_invalid")
        self.assertIsNone(r["duality_gap_if_both_feasible"])
    def test_invalid_input_or_binding_refusals(self):
        p,c=base();s=scenario(p,c,"x",[(0,0,-4)])
        for field,value in (("baseline_problem_sha256","0"*64),("baseline_certificate_sha256","0"*64),("id","!!!")):
            t=copy.deepcopy(s);t[field]=value;self.assertEqual(invoke(req(p,c,[t]))[0],2)
        for field,value in (("old_cost",-4),("new_cost",-5),("new_cost",True),("row",True),("column",9),("new_cost",10**9+1)):
            t=copy.deepcopy(s);t["changes"][0][field]=value;self.assertEqual(invoke(req(p,c,[t]))[0],2)
        t=copy.deepcopy(s);t["changes"]*=2;self.assertEqual(invoke(req(p,c,[t]))[0],2)
        self.assertEqual(invoke(req(p,c,[s,s]))[0],2)
        t=copy.deepcopy(c);t["row_potentials"][0]+=1;self.assertEqual(invoke(req(p,t,[]))[0],2)
        self.assertEqual(invoke(None,raw='{"operation":"cost_sensitivity","operation":"cost_sensitivity"}')[0],2)
    def test_seeded_independent_small_oracles(self):
        rng=random.Random(6063)
        for _ in range(28):
            n,m=rng.randint(1,5),rng.randint(1,4);cols=[rng.randrange(m) for _ in range(n)]
            used=[cols.count(j) for j in range(m)];cap=[v+rng.randrange(2) for v in used]
            y=[rng.randrange(-6,7) for _ in range(n)];b=[-rng.randrange(4) if cap[j]==used[j] else 0 for j in range(m)]
            a=[[y[i]+b[j] if j==cols[i] else (None if rng.randrange(4)==0 else y[i]+b[j]+rng.randrange(4)) for j in range(m)] for i in range(n)]
            p={"costs":a,"capacities":cap};c=cert(p,cols,y,b);i,j=rng.randrange(n),rng.randrange(m)
            value=rng.choice([None,y[i]+b[j]-1,y[i]+b[j],y[i]+b[j]+1])
            if value==a[i][j]:value=y[i]+b[j]+2
            if value==a[i][j]:value=y[i]+b[j]+3
            r=run(req(p,c,[scenario(p,c,"s",[(i,j,value)])]))["scenarios"][0]
            q=copy.deepcopy(p);q["costs"][i][j]=value;good=oracle(q)
            chosen=[z for z in good if z[1]==tuple(cols)]
            self.assertEqual(r["fixed_assignment_feasible"],bool(chosen))
            if chosen:self.assertEqual(r["primal_objective"],chosen[0][0])
            if r["proof_status"]=="retained_optimality":self.assertEqual(chosen[0][0],good[0][0])
            if r["candidate_dual_feasible"] and good:self.assertLessEqual(r["certified_lower_bound"],good[0][0])
    def test_bounds_and_independent_scenarios(self):
        p,c=base();ss=[scenario(p,c,"s"+str(i),[(0,0,0+i)]) for i in range(16)]
        r=run(req(p,c,ss));self.assertEqual(len(r["scenarios"]),16)
        self.assertTrue(all(x["proof_status"]=="retained_optimality" for x in r["scenarios"]))
        self.assertTrue(all(x["changes"][0]["old_cost"]==-5 for x in r["scenarios"]))
        ss.append(scenario(p,c,"extra",[(0,0,20)]));self.assertEqual(invoke(req(p,c,ss))[0],2)
        p={"costs":[[0]*8 for _ in range(12)],"capacities":[2,2,2,2,2,2,2,0]}
        c=cert(p,[i//2 for i in range(12)],[0]*12,[0]*8)
        s=scenario(p,c,"full",[(i,j,1) for i in range(12) for j in range(8)])
        out=run(req(p,c,[s]))["scenarios"][0]
        self.assertEqual(len(out["changes"]),96);self.assertEqual(out["proof_status"],"candidate_certificate_invalid")
if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(SensitivityTests)
    outcome=unittest.TextTestRunner(verbosity=2).run(suite)
    print("CLI_INVOCATIONS",CLI_COUNT);sys.exit(not outcome.wasSuccessful())
