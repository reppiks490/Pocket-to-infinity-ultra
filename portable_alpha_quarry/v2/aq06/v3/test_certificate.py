"""Tests exercise the fixed CLI; injected CLI_CODE only supports read-only worker replay."""
import copy,itertools,json,random,subprocess,sys,unittest
from pathlib import Path
CLI_COUNT=0
def invoke(request,raw=None):
    global CLI_COUNT
    CLI_COUNT+=1
    cmd=[sys.executable,"-B"]
    cmd+=["-c",CLI_CODE] if "CLI_CODE" in globals() else [str(Path(__file__).with_name("certificate.py"))]
    p=subprocess.run(cmd,input=raw if raw is not None else json.dumps(request),text=True,capture_output=True,timeout=15)
    if p.stderr:raise AssertionError(p.stderr)
    return p.returncode,json.loads(p.stdout)
def oracle(problem):
    costs,caps=problem["costs"],problem["capacities"]
    good=[]
    for cols in itertools.product(range(len(caps)),repeat=len(costs)):
        if any(cols.count(j)>c for j,c in enumerate(caps)):continue
        if any(costs[i][j] is None for i,j in enumerate(cols)):continue
        good.append((sum(costs[i][j] for i,j in enumerate(cols)),cols))
    return sorted(good)
def cert(p):
    rc,r=invoke({"operation":"certify","problem":p})
    assert rc==0,(rc,r)
    return r
class CertificateTests(unittest.TestCase):
    def test_signed_ties_and_verifier(self):
        p={"costs":[[-2,-2,None],[-1,-1,0]],"capacities":[1,1,0]}
        c=cert(p)
        self.assertEqual(c["status"],"optimal")
        self.assertEqual((c["optimum_cost"],c["canonical_columns"],c["feasible_count"],c["optimal_count"]),(-3,[0,1],2,2))
        self.assertEqual(invoke({"operation":"verify","problem":p,"certificate":c}),(0,{"valid":True}))
    def test_infeasible_witness_exact(self):
        p={"costs":[[2,None],[1,None],[None,3]],"capacities":[1,1]}
        c=cert(p);self.assertEqual(c["status"],"infeasible");self.assertEqual(c["feasible_count"],0)
        w=c["hall_witness"];rows=w["rows"]
        ns=sorted({j for i in rows for j,v in enumerate(p["costs"][i]) if v is not None})
        self.assertEqual(w["neighbor_columns"],ns)
        self.assertEqual(w["neighbor_capacity"],sum(p["capacities"][j] for j in ns))
        self.assertEqual(w["deficiency"],len(rows)-w["neighbor_capacity"]);self.assertGreater(w["deficiency"],0)
        self.assertEqual(invoke({"operation":"verify","problem":p,"certificate":c}),(0,{"valid":True}))
    def test_mutations_and_problem_binding(self):
        p={"costs":[[0,0],[1,1]],"capacities":[1,1]};c=cert(p)
        for key,val in (("optimum_cost",True),("canonical_columns",[1,0]),("feasible_count",3),("problem_sha256","0"*64),("optimal_count",1),("status","infeasible")):
            bad=copy.deepcopy(c);bad[key]=val
            self.assertEqual(invoke({"operation":"verify","problem":p,"certificate":bad})[0],2)
        changed=copy.deepcopy(p);changed["costs"][0][0]=2
        self.assertEqual(invoke({"operation":"verify","problem":changed,"certificate":c})[0],2)
        q={"costs":[[0],[1]],"capacities":[1]};bad=cert(q);bad["hall_witness"]["deficiency"]=False
        self.assertEqual(invoke({"operation":"verify","problem":q,"certificate":bad})[0],2)
    def test_what_if_and_no_mutation(self):
        p={"costs":[[0,4],[1,1]],"capacities":[1,1]}
        req={"operation":"compare","problem":p,"perturbations":[{"column":0,"new_capacity":2},{"column":0,"new_capacity":0}]}
        rc,r=invoke(req);self.assertEqual(rc,0)
        self.assertEqual(r["baseline"]["optimum_cost"],1)
        self.assertEqual(r["scenarios"][0]["cost_delta"],0)
        self.assertEqual(r["scenarios"][0]["certificate"]["canonical_columns"],[0,0])
        self.assertEqual(r["scenarios"][1]["certificate"]["status"],"infeasible")
        self.assertIsNone(r["scenarios"][1]["cost_delta"])
        self.assertEqual(p["capacities"],[1,1])
        self.assertEqual(r["baseline"],cert(p))
    def test_infeasible_to_feasible(self):
        p={"costs":[[0],[2]],"capacities":[1]}
        rc,r=invoke({"operation":"compare","problem":p,"perturbations":[{"column":0,"new_capacity":2}]})
        self.assertEqual(rc,0);self.assertEqual(r["baseline"]["status"],"infeasible")
        self.assertEqual(r["scenarios"][0]["certificate"]["optimum_cost"],2)
        self.assertIsNone(r["scenarios"][0]["cost_delta"])
    def test_independent_generated_oracles(self):
        rng=random.Random(266)
        for _ in range(36):
            n,m=rng.randint(1,5),rng.randint(1,4)
            p={"costs":[[rng.choice([None,-3,-1,0,1,4]) for j in range(m)] for i in range(n)],"capacities":[rng.randrange(4) for _ in range(m)]}
            good=oracle(p);c=cert(p)
            self.assertEqual(c["feasible_count"],len(good))
            if good:
                best,cols=good[0];self.assertEqual((c["status"],c["optimum_cost"],c["canonical_columns"],c["optimal_count"]),("optimal",best,list(cols),sum(x[0]==best for x in good)))
            else:self.assertEqual(c["status"],"infeasible")
    def test_boundary_and_refusals(self):
        p={"costs":[[0]*4 for _ in range(8)],"capacities":[2]*4}
        c=cert(p);self.assertEqual(c["search_count"],65536);self.assertEqual(c["feasible_count"],2520);self.assertEqual(c["optimal_count"],2520)
        for invalid in (
            {"operation":"certify","problem":{"costs":[[0]*4 for _ in range(9)],"capacities":[3]*4}},
            {"operation":"certify","problem":{"costs":[[True]],"capacities":[1]}},
            {"operation":"certify","problem":{"costs":[[0]],"capacities":[True]}},
            {"operation":"certify","problem":{"costs":[[0]],"capacities":[-1]}},
            {"operation":"compare","problem":{"costs":[[0]],"capacities":[1]},"perturbations":[{"column":0,"new_capacity":1},{"column":0,"new_capacity":1}]},
            {"operation":"compare","problem":{"costs":[[0]],"capacities":[1]},"perturbations":[{"column":1,"new_capacity":2}]},
            {"operation":"certify","problem":{"costs":[[0]],"capacities":[1]},"extra":1}):
            self.assertEqual(invoke(invalid)[0],2)
        self.assertEqual(invoke(None,raw='{"operation":"certify","operation":"verify","problem":{}}')[0],2)
if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(CertificateTests)
    outcome=unittest.TextTestRunner(verbosity=2).run(suite)
    print("CLI_INVOCATIONS",CLI_COUNT)
    sys.exit(not outcome.wasSuccessful())
