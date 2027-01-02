import copy,itertools,json,subprocess,sys,unittest,random,tempfile,shutil,py_compile,os
from pathlib import Path
P=Path(__file__).resolve().parent
def fixture():
    b=dict(required_columns=["r"],candidates=[dict(column="a",cost=1),dict(column="b",cost=1),dict(column="c",cost=0)],strata=[dict(stratum_id="x",minimum_complete=1,rows=[dict(r=0,a=False,b=1,c=None),dict(r=True,a=0,b=0),dict(a=1,b=1,c=1)]),dict(stratum_id="y",minimum_complete=1,rows=[dict(r="v",a=0,b=False),dict(r=None,a=1,b=1,c=1)])])
    a=copy.deepcopy(b)
    a["strata"][0]["rows"]=[dict(r=0,a=None,b=1,c=False),dict(r=True,b=0,c=0),dict(r=False,c=1)]
    a["strata"][1]["rows"]=[dict(r="v",a=None,b=False,c=0),dict(r=0,b=0,c=1)]
    return dict(before=b,after=a)
def call(r,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(P/"frontier_stability.py")],input=raw if raw is not None else json.dumps(r).encode(),capture_output=True)
def oracle(spec):
    names=sorted(c["column"] for c in spec["candidates"]);cost={c["column"]:c["cost"] for c in spec["candidates"]}
    groups=sorted(spec["strata"],key=lambda x:x["stratum_id"]);out={}
    for k in range(len(names)+1):
        for cols in itertools.combinations(names,k):
            counts=tuple(sum(all(c in row and row[c] is not None for c in spec["required_columns"]+list(cols)) for row in g["rows"]) for g in groups)
            out[cols]=(sum(cost[c] for c in cols),counts,all(n>=g["minimum_complete"] for n,g in zip(counts,groups)))
    F={c for c,v in out.items() if v[2]}
    def dominates(a,b,global_mode):
        A,B=out[a],out[b]
        return (len(a)>=len(b) if global_mode else len(a)==len(b)) and A[0]<=B[0] and all(x>=y for x,y in zip(A[1],B[1])) and ((global_mode and len(a)>len(b)) or A[0]<B[0] or A[1]!=B[1])
    per={a for a in F if not any(dominates(b,a,False) for b in F)}
    glob={a for a in F if not any(dominates(b,a,True) for b in F)}
    return out,F,per,glob
def subsets(x):return {tuple(v) for v in x}
class Test(unittest.TestCase):
    def ok(self,r):
        q=call(r);self.assertEqual(q.returncode,0,q.stderr.decode());return json.loads(q.stdout)
    def reject(self,r=None,raw=None,code="INVALID_INPUT"):
        q=call(r,raw);self.assertEqual(q.returncode,2,q.stderr.decode());self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],code)
    def check(self,r):
        x=self.ok(r);b,bf,bp,bg=oracle(r["before"]);a,af,ap,ag=oracle(r["after"])
        rows={tuple(v["optional_columns"]):v for v in x["subsets"]};self.assertEqual(set(rows),set(b))
        for k in b:
            v=rows[k];self.assertEqual(v["optional_cost"],b[k][0]);self.assertEqual(v["before_support"],list(b[k][1]));self.assertEqual(v["after_support"],list(a[k][1]));self.assertEqual(v["support_delta"],[i-j for i,j in zip(a[k][1],b[k][1])])
            self.assertEqual(v["before_feasible"],k in bf);self.assertEqual(v["after_feasible"],k in af)
        for name,B,A in (("feasible",bf,af),("global_frontier",bg,ag)):
            v=x[name];self.assertEqual(subsets(v["entered"]),A-B);self.assertEqual(subsets(v["exited"]),B-A);self.assertEqual(subsets(v["retained"]),A&B)
        for row in x["per_cardinality"]:
            k=row["optional_count"];B={v for v in bp if len(v)==k};A={v for v in ap if len(v)==k}
            v=row["frontier"];self.assertEqual(subsets(v["entered"]),A-B);self.assertEqual(subsets(v["exited"]),B-A);self.assertEqual(subsets(v["retained"]),A&B)
        return x
    def test_fixture_gained_lost(self):
        x=self.check(fixture());self.assertIn(["a"],x["feasible"]["exited"]);self.assertIn(["c"],x["feasible"]["entered"])
    def test_equal_ties_preserved(self):
        r=fixture();r["after"]=copy.deepcopy(r["before"]);x=self.check(r);v=x["per_cardinality"][1]["frontier"]["retained"];self.assertIn(["a"],v);self.assertIn(["b"],v)
    def test_permutation(self):
        r=fixture();x=self.ok(r)
        for spec in (r["before"],r["after"]):
            spec["candidates"].reverse();spec["strata"].reverse()
            for g in spec["strata"]:g["rows"].reverse()
        self.assertEqual(x,self.ok(r))
    def test_required_mismatch(self):
        r=fixture();r["after"]["required_columns"]=["different"];self.reject(r,code="CONTRACT_MISMATCH")
    def test_cost_mismatch(self):
        r=fixture();r["after"]["candidates"][0]["cost"]=2;self.reject(r,code="CONTRACT_MISMATCH")
    def test_threshold_mismatch(self):
        r=fixture();r["after"]["strata"][0]["minimum_complete"]=0;self.reject(r,code="CONTRACT_MISMATCH")
    def test_stratum_mismatch(self):
        r=fixture();r["after"]["strata"][0]["stratum_id"]="different";self.reject(r,code="CONTRACT_MISMATCH")
    def test_candidate_mismatch(self):
        r=fixture();r["after"]["candidates"][0]["column"]="different";self.reject(r,code="CONTRACT_MISMATCH")
    def test_empty_strata_rows_zero_threshold(self):
        r=fixture()
        for spec in (r["before"],r["after"]):
            for s in spec["strata"]:s.update(rows=[],minimum_complete=0)
        x=self.check(r);self.assertEqual(len(x["feasible"]["retained"]),8)
    def test_no_feasible(self):
        r=fixture()
        for spec in (r["before"],r["after"]):
            for s in spec["strata"]:s.update(rows=[],minimum_complete=1)
        x=self.check(r);self.assertEqual(x["feasible"]["retained"],[])
    def test_zero_optional(self):
        r=fixture()
        for spec in (r["before"],r["after"]):spec["candidates"]=[]
        self.check(r)
    def test_typed_observed_nonnull(self):
        r=fixture()
        for spec in (r["before"],r["after"]):
            spec["required_columns"]=[];spec["candidates"]=[dict(column="a",cost=0)]
            spec["strata"]=[dict(stratum_id="s",minimum_complete=0,rows=[{"a":False},{"a":0},{"a":0.0},{"a":""},{"a":None},{}])]
        x=self.check(r);self.assertEqual(x["subsets"][1]["before_support"],[4])
    def test_nested_payload_refuses(self):
        r=fixture();r["before"]["strata"][0]["rows"][0]["unused"]={};self.reject(r)
    def test_duplicate_json(self):self.reject(raw=b'{"before":{},"before":{}}')
    def test_caps(self):
        r=fixture()
        for spec in (r["before"],r["after"]):spec["candidates"]=[dict(column=str(i),cost=0) for i in range(9)]
        self.reject(r);self.reject(raw=b" "*524289)
    def test_seeded_oracle(self):
        rng=random.Random(606)
        for _ in range(80):
            names=list("abcd")[:rng.randrange(0,5)]
            b=dict(required_columns=["r"],candidates=[dict(column=c,cost=rng.randrange(3)) for c in names],strata=[dict(stratum_id=f"s{i}",minimum_complete=rng.randrange(3),rows=[]) for i in range(rng.randrange(1,4))])
            a=copy.deepcopy(b)
            for spec in (b,a):
                for g in spec["strata"]:
                    g["rows"]=[{c:rng.choice([None,False,0,1,""]) for c in ["r"]+names if rng.randrange(3)} for _ in range(rng.randrange(0,6))]
            self.check(dict(before=b,after=a))
    def test_row_denominators_separate(self):
        x=self.check(fixture());self.assertEqual(x["stratum_denominators"],[dict(stratum_id="x",before_rows=3,after_rows=3,row_delta=0),dict(stratum_id="y",before_rows=2,after_rows=2,row_delta=0)])
        r=fixture();r["after"]["strata"][0]["rows"].append({"r":False,"c":0});x=self.check(r);self.assertEqual(x["stratum_denominators"][0]["row_delta"],1)
    def test_work_boundary_and_row_cap(self):
        spec=dict(required_columns=[],candidates=[dict(column=str(i),cost=0) for i in range(8)],strata=[dict(stratum_id=str(i),minimum_complete=0,rows=[]) for i in range(4)])
        x=self.check(dict(before=spec,after=spec));self.assertEqual(len(x["subsets"]),256)
        r=fixture();r["before"]["strata"][0]["rows"]=[{"r":0}]*257;self.reject(r)
    def test_dependency_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"portable_lattice"/"l06";shutil.copytree(P.parent,dest)
            dep=dest/"observed-frontier/observed_frontier.py";dep.write_bytes(dep.read_bytes()+b"\n# tamper")
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"frontier-stability/frontier_stability.py")],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(q.returncode,2);self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH")
    def test_benign_cache_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"portable_lattice"/"l06";shutil.copytree(P.parent,dest)
            dep=dest/"missingness.py";original=dep.read_bytes();first,rest=original.split(b"\n",1)
            marker=b'print("BENIGN_CACHE_MARKER")';changed=marker+b" "*(len(first)-len(marker))+b"\n"+rest
            self.assertEqual(len(changed),len(original));dep.write_bytes(changed);st=dep.stat()
            cache=py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP);self.assertTrue(Path(cache).is_file())
            dep.write_bytes(original);os.utime(dep,ns=(st.st_atime_ns,st.st_mtime_ns))
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"frontier-stability/frontier_stability.py")],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(q.returncode,0,q.stderr.decode());self.assertNotIn(b"BENIGN_CACHE_MARKER",q.stdout+q.stderr)
            self.assertIn(["c"],json.loads(q.stdout)["feasible"]["entered"])
if __name__=="__main__":unittest.main()
