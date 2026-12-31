"""Independent direct row-count/subset/dominance oracle."""
from itertools import combinations
import copy,json,random,subprocess,sys,tempfile,shutil,py_compile
from pathlib import Path
import unittest
import observed_frontier as m
missingness=m.missingness

def req(required,candidates,strata):
    return dict(required_columns=required,candidates=[dict(column=c,cost=v) for c,v in candidates],
                strata=[dict(stratum_id=s,minimum_complete=n,rows=r) for s,n,r in strata])
def oracle(q):
    mandatory=q["required_columns"];candidates={x["column"]:x["cost"] for x in q["candidates"]}
    strata=sorted(q["strata"],key=lambda x:x["stratum_id"])
    feasible=[]
    for n in range(len(candidates)+1):
        for cols in combinations(sorted(candidates),n):
            support=tuple(sum(all(c in row and row[c] is not None for c in mandatory+list(cols)) for row in s["rows"]) for s in strata)
            if all(x>=s["minimum_complete"] for x,s in zip(support,strata)):
                feasible.append((cols,sum(candidates[c] for c in cols),support))
    def dominates(a,b,global_=False):
        ca,xa,sa=a;cb,xb,sb=b
        return (len(ca)>=len(cb) if global_ else len(ca)==len(cb)) and xa<=xb and all(x>=y for x,y in zip(sa,sb)) and (xa<xb or sa!=sb or (global_ and len(ca)>len(cb)))
    return feasible,[a for a in feasible if not any(dominates(b,a) for b in feasible)],[a for a in feasible if not any(dominates(b,a,True) for b in feasible)]
def normalized(entry):return (tuple(entry["optional_columns"]),entry["optional_cost"],tuple(entry["complete_support"]))
class Tests(unittest.TestCase):
    def check(self,q):
        z=m.audit(q);feasible,local,global_=oracle(q)
        self.assertEqual(z["feasible_subset_count"],len(feasible))
        self.assertEqual(z["evaluated_subset_count"],1<<len(q["candidates"]))
        self.assertEqual({normalized(x) for v in z["frontier_by_optional_count"] for x in v["subsets"]},set(local))
        self.assertEqual({normalized(x) for x in z["global_frontier"]},set(global_))
        self.assertFalse(z["actual_selection_performed"])
        return z
    def test_pairwise_falsifier(self):
        cols=["a","b","c"]
        rows=lambda patterns:[{c:0 for c,bit in zip(cols,p) if bit} for p in patterns]
        even=rows([(0,0,0),(0,1,1),(1,0,1),(1,1,0)])
        odd=rows([(0,0,1),(0,1,0),(1,0,0),(1,1,1)])
        a,b=[missingness.report(r,cols) for r in (even,odd)]
        self.assertEqual(a["column_counts"],b["column_counts"]);self.assertEqual(a["pairs"],b["pairs"])
        qa=req([],[(c,1) for c in cols],[("s",1,even)])
        qb=req([],[(c,1) for c in cols],[("s",1,odd)])
        x,y=self.check(qa),self.check(qb)
        self.assertEqual(x["frontier_by_optional_count"][3]["subsets"],[])
        self.assertEqual(len(y["frontier_by_optional_count"][3]["subsets"]),1)
    def test_absent_null_zero_and_ties(self):
        q=req(["r"],[("a",1),("b",1)],[("s",1,[{"r":0,"a":False,"b":""},{"r":None,"a":0},{"a":1},{"r":True,"a":None,"b":None}])])
        z=self.check(q)
        self.assertEqual([x["optional_columns"] for x in z["frontier_by_optional_count"][1]["subsets"]],[["a"],["b"]])
        self.assertEqual(z["required_complete_support"],[2])
    def test_strata_and_empty(self):
        z=self.check(req(["r"],[("a",0)],[("x",1,[{"r":1,"a":1}]),("empty",0,[])]))
        self.assertEqual(z["required_complete_support"],[0,1])
        z=self.check(req(["r"],[("a",0)],[("x",0,[{"a":1}]),("empty",1,[])]))
        self.assertEqual(z["feasible_subset_count"],0)
        self.assertFalse(z["required_feasible"])
    def test_cost_support_conflict(self):
        q=req([], [("a",0),("b",1),("c",2)],[("s1",0,[{"a":1,"b":1},{"c":1},{"b":1,"c":1}]),("s2",0,[{"a":1},{"b":1,"c":1},{"c":1}])])
        self.check(q)
    def test_seeded(self):
        rng=random.Random(44221)
        for _ in range(150):
            cols=["a","b","c","d","e"][:rng.randrange(1,6)]
            mandatory=["r"] if rng.randrange(2) else []
            strata=[]
            for i in range(rng.randrange(1,4)):
                rows=[{c:rng.choice([None,0,False,"",1.5]) for c in cols+mandatory if rng.randrange(3)} for _ in range(rng.randrange(6))]
                strata.append((str(i),rng.randrange(3),rows))
            self.check(req(mandatory,[(c,rng.randrange(4)) for c in cols],strata))
    def test_validation(self):
        q=req(["r"],[("a",0)],[("s",0,[{"r":1}])])
        for bad in [
            req(["r","r"],[("a",0)],[("s",0,[])]),req(["r"],[("r",0)],[("s",0,[])]),
            req([],[],[("s",0,[])]),req([], [("a",True)],[("s",0,[])]),
            req([], [("a",-1)],[("s",0,[])]),req([], [("a",1.0)],[("s",0,[])]),
            req([], [("a",2**31)],[("s",0,[])]),req([], [("a",0)],[("s",False,[])]),
            req([], [("a",0)],[("s",0,[]),("s",0,[])]),req([], [("a",0)],[("s",1001,[])]),
            req([], [("a",0)],[("s",0,[{"ignored":{"x":1}}])]),
            dict(q,extra=True),dict(q,strata=[]),req([],[(str(i),0) for i in range(13)],[("s",0,[])]),
        ]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):m.audit(bad)
    def test_bound_and_permutation(self):
        q=req([],[(str(i),0) for i in range(12)],[("s",0,[{}]*1000)])
        z=m.audit(q)
        self.assertEqual(z["evaluated_subset_count"],4096);self.assertEqual(z["feasible_subset_count"],4096)
        self.assertLessEqual(z["work"]["dominance_pair_checks"],8386560)
        self.assertEqual(len(z["frontier_by_optional_count"][6]["subsets"]),924)
        self.assertEqual(z["global_frontier"][0]["optional_columns"],[])
        self.assertEqual(z["global_frontier"][-1]["optional_columns"],sorted(str(i) for i in range(12)))
        cli=Path(__file__).with_name("observed_frontier.py")
        response=subprocess.run([sys.executable,"-I","-B",str(cli)],input=json.dumps(q).encode(),capture_output=True)
        self.assertEqual(response.returncode,0,response.stderr)
        self.assertEqual(json.loads(response.stdout),z)
        p=copy.deepcopy(q);p["candidates"].reverse()
        self.assertEqual(z,m.audit(p))
    def test_dependency_tamper_refused_before_activation(self):
        # Disposable trusted synthetic fixture; the sole appended marker is benign.
        here=Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as td:
            dst=Path(td)/"portable_lattice"/"l06"
            (dst/"observed-frontier").mkdir(parents=True)
            cli=dst/"observed-frontier"/"observed_frontier.py"
            shutil.copyfile(here/"observed_frontier.py",cli)
            dep=dst/"missingness.py"
            shutil.copyfile(here.parent/"missingness.py",dep)
            raw=json.dumps(req([], [("a",0)],[("s",0,[{"a":1}])])).encode()
            good=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True)
            self.assertEqual(good.returncode,0,good.stderr)
            original=dep.read_bytes()
            dep.write_bytes(original+b'\nprint("BENIGN_UNCHECKED_PYC")\n')
            py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
            dep.write_bytes(original)
            (cli.parent/"missingness.py").write_text('print("BENIGN_SHADOW_MODULE")\n')
            no_shadow=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True)
            self.assertEqual(no_shadow.returncode,0,no_shadow.stderr)
            self.assertEqual(no_shadow.stdout,good.stdout)
            self.assertNotIn(b"BENIGN_",no_shadow.stdout+no_shadow.stderr)
            dep.write_bytes(original+b'\nprint("BENIGN_UNEXPECTED_ACTIVATION")\n')
            bad=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True)
            self.assertEqual(bad.stdout,b"")
            self.assertEqual(bad.returncode,2)
            self.assertNotIn(b"BENIGN_UNEXPECTED_ACTIVATION",bad.stderr)
            self.assertEqual(json.loads(bad.stderr)["error"]["code"],"DEPENDENCY_MISMATCH")
            dep.unlink()
            missing=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True)
            self.assertEqual(missing.stdout,b"");self.assertEqual(missing.returncode,2)
            self.assertEqual(json.loads(missing.stderr)["error"]["code"],"DEPENDENCY_MISMATCH")
    def test_actual_cli(self):
        q=req(["r"],[("a",0)],[("s",0,[{"r":0,"a":1}])])
        raw=json.dumps(q).encode();cli=Path(__file__).with_name("observed_frontier.py")
        for payload in (raw,raw+b" "*(1048576-len(raw))):
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=payload,capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),m.audit(q))
        for payload in (b'{"strata":[],"strata":[]}',b'\xff',b' '*1048577,b'{"x":NaN}'):
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=payload,capture_output=True)
            self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
if __name__=="__main__":unittest.main()
