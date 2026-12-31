"""Independent exact fixed-CLI tests for primal/dual proof verification."""
import copy,hashlib,itertools,json,random,subprocess,sys,unittest
from pathlib import Path
CLI_COUNT=0
def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def request(p,cols,y,b):
    total=sum(p["costs"][i][j] for i,j in enumerate(cols))
    return {"operation":"verify_dual","problem":p,"certificate":{"schema":"aq06.integer-primal-dual.v1","problem_sha256":sha(p),"columns":cols,"row_potentials":y,"resource_multipliers":b,"declared_cost":total}}
def invoke(req,raw=None):
    global CLI_COUNT
    CLI_COUNT+=1
    cmd=[sys.executable,"-B"]+(["-c",CLI_CODE] if "CLI_CODE" in globals() else [str(Path(__file__).with_name("dual_certificate.py"))])
    p=subprocess.run(cmd,input=raw if raw is not None else json.dumps(req),text=True,capture_output=True,timeout=15)
    if p.stderr:raise AssertionError(p.stderr)
    return p.returncode,json.loads(p.stdout)
def verify(r):
    rc,o=invoke(r);assert rc==0,(rc,o);return o
def independent(p):
    a,c=p["costs"],p["capacities"];vals=[]
    for cols in itertools.product(range(len(c)),repeat=len(a)):
        if any(cols.count(j)>c[j] for j in range(len(c))):continue
        if any(a[i][j] is None for i,j in enumerate(cols)):continue
        vals.append((sum(a[i][j] for i,j in enumerate(cols)),cols))
    return sorted(vals)
def large_fixture():
    n,m=12,8;y=[i-5 for i in range(n)];b=[-3,-2,-1,-4,-5,-6,0,-7]
    cols=[i//2 for i in range(n)];cap=[2,2,2,2,2,2,2,0]
    matrix=[]
    for i in range(n):
        matrix.append([y[i]+b[j] if j==cols[i] else (None if (i+j)%5==0 else y[i]+b[j]+1+(i+j)%3) for j in range(m)])
    return request({"costs":matrix,"capacities":cap},cols,y,b)
class DualTests(unittest.TestCase):
    def test_tied_optima_not_canonical(self):
        p={"costs":[[-5,-2,None],[-4,0,-1]],"capacities":[1,1,1]}
        a=verify(request(p,[1,0],[-2,-1],[-3,0,0]))
        self.assertEqual(a["status"],"optimal_objective_certified")
        self.assertEqual((a["primal_objective"],a["dual_objective"]),(-6,-6))
        self.assertFalse(a["canonical_tie_certified"]);self.assertFalse(a["uniqueness_certified"])
        self.assertEqual(independent(p)[0],(-6,(0,2)))
        b=verify(request(p,[0,2],[-2,-1],[-3,0,0]))
        self.assertEqual(b["primal_objective"],-6);self.assertFalse(b["canonical_tie_certified"])
    def test_large_beyond_exhaustive_cap(self):
        r=large_fixture();o=verify(r)
        self.assertEqual(o["candidate_tuple_count"],8**12)
        self.assertGreater(o["candidate_tuple_count"],65536)
        self.assertEqual(o["primal_objective"],-36);self.assertEqual(o["dual_objective"],-36)
        self.assertEqual(o["used_capacities"],[2,2,2,2,2,2,0,0])
        self.assertEqual(o["remaining_capacities"],[0,0,0,0,0,0,2,0])
        self.assertEqual(o["allowed_edge_checks"],sum(v is not None for row in r["problem"]["costs"] for v in row))
        self.assertEqual(o["forbidden_edges"],sum(v is None for row in r["problem"]["costs"] for v in row))
    def test_primal_and_dual_tamper(self):
        p={"costs":[[-5,-2,None],[-4,0,-1]],"capacities":[1,1,1]}
        r=request(p,[1,0],[-2,-1],[-3,0,0])
        for field,value in (("problem_sha256","0"*64),("columns",[2,0]),("columns",[0,0]),("columns",[True,0]),("row_potentials",[-1,-1]),("resource_multipliers",[1,0,0]),("resource_multipliers",[-3,0,-1]),("declared_cost",-5),("schema","v2")):
            bad=copy.deepcopy(r);bad["certificate"][field]=value
            self.assertEqual(invoke(bad)[0],2)
        bad=copy.deepcopy(r);bad["problem"]["costs"][0][0]=-6
        self.assertEqual(invoke(bad)[0],2)
    def test_dual_every_allowed_edge_and_complementarity(self):
        p={"costs":[[2,1],[0,2]],"capacities":[2,1]}
        # Assigned edges both tight, declared primal correct, but unselected edge violated.
        self.assertEqual(invoke(request(p,[0,0],[2,0],[0,0]))[1]["error"],"allowed_edge_dual_violation")
        # Feasible, all allowed inequalities and selected tight, but negative multiplier on slack capacity.
        self.assertEqual(invoke(request(p,[1,0],[2,1],[-1,-1]))[1]["error"],"resource_complementarity")
        # Feasible dual is a lower bound only, selected edge not tight.
        self.assertEqual(invoke(request(p,[1,0],[0,0],[0,0]))[1]["error"],"selected_edge_not_tight")
    def test_zero_capacity_resource(self):
        p={"costs":[[2,-100]],"capacities":[1,0]}
        r=request(p,[0],[2],[0,-102]);out=verify(r)
        self.assertEqual(out["primal_objective"],2)
        self.assertEqual(out["remaining_capacities"],[0,0])
        bad=copy.deepcopy(r);bad["certificate"]["resource_multipliers"]=[0,-101]
        self.assertEqual(invoke(bad)[1]["error"],"allowed_edge_dual_violation")
    def test_generated_independent_small_oracles(self):
        rng=random.Random(606)
        for _ in range(30):
            n,m=rng.randint(1,5),rng.randint(1,4);cols=[rng.randrange(m) for i in range(n)]
            used=[cols.count(j) for j in range(m)];cap=[v+rng.randrange(2) for v in used]
            y=[rng.randrange(-8,9) for i in range(n)]
            b=[-rng.randrange(5) if cap[j]==used[j] else 0 for j in range(m)]
            a=[]
            for i in range(n):
                a.append([y[i]+b[j] if j==cols[i] else (None if rng.randrange(4)==0 else y[i]+b[j]+rng.randrange(5)) for j in range(m)])
            p={"costs":a,"capacities":cap};out=verify(request(p,cols,y,b));good=independent(p)
            self.assertEqual(out["primal_objective"],good[0][0]);self.assertIn((good[0][0],tuple(cols)),good)
    def test_schema_boundaries(self):
        p={"costs":[[-10**9]],"capacities":[1]}
        self.assertEqual(verify(request(p,[0],[-10**9],[0]))["primal_objective"],-10**9)
        r=request(p,[0],[-10**9],[0]);bad=copy.deepcopy(r);bad["certificate"]["row_potentials"]=[10**12+1]
        self.assertEqual(invoke(bad)[0],2)
        for field,value in (("costs",[[True]]),("capacities",[True]),("capacities",[13]),("costs",[[0]]*13)):
            bad=copy.deepcopy(r);bad["problem"][field]=value;bad["certificate"]["problem_sha256"]=sha(bad["problem"]);self.assertEqual(invoke(bad)[0],2)
        self.assertEqual(invoke(None,raw='{"operation":"verify_dual","operation":"verify_dual"}')[0],2)
if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(DualTests)
    outcome=unittest.TextTestRunner(verbosity=2).run(suite)
    print("CLI_INVOCATIONS",CLI_COUNT);sys.exit(not outcome.wasSuccessful())
