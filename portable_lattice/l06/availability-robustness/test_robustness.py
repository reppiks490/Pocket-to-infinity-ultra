import copy,hashlib,itertools,json,subprocess,sys,unittest,random,tempfile,shutil,py_compile,os
from pathlib import Path
P=Path(__file__).resolve().parent
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")).hexdigest()
def wrap(spec,cells):return dict(snapshot=spec,snapshot_sha256=digest(spec),uncertain_cells=cells)
def cell(s,i,c,state):return dict(stratum_id=s,row_index=i,column=c,baseline_state=state,allowed_states=["unavailable","available"])
def fixture():
    spec=dict(required_columns=["r"],candidates=[dict(column="a",cost=0),dict(column="b",cost=1)],strata=[dict(stratum_id="x",minimum_complete=1,rows=[dict(r=1,a=0,b=0),dict(r=1,a=False)]),dict(stratum_id="y",minimum_complete=1,rows=[dict(r=1,b=False),dict(r=None,a=None,b=1)])])
    return wrap(spec,[cell("y",0,"a","absent"),cell("y",1,"a","null")])
def call(r,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(P/"availability_robustness.py")],input=raw if raw is not None else json.dumps(r).encode(),capture_output=True)
def oracle(r,mask):
    s=r["snapshot"];cells=sorted(r["uncertain_cells"],key=lambda x:(x["stratum_id"],x["row_index"],x["column"]))
    active={(c["stratum_id"],c["row_index"],c["column"]) for i,c in enumerate(cells) if mask&(1<<i)}
    names=sorted(x["column"] for x in s["candidates"]);cost={x["column"]:x["cost"] for x in s["candidates"]}
    groups=sorted(s["strata"],key=lambda g:g["stratum_id"]);out={}
    for k in range(len(names)+1):
        for cols in itertools.combinations(names,k):
            counts=tuple(sum(all((c in row and row[c] is not None) or (g["stratum_id"],i,c) in active for c in s["required_columns"]+list(cols)) for i,row in enumerate(g["rows"])) for g in groups)
            out[cols]=(sum(cost[c] for c in cols),counts,all(n>=g["minimum_complete"] for n,g in zip(counts,groups)))
    F={c for c,v in out.items() if v[2]}
    def dom(a,b,glob):
        A,B=out[a],out[b]
        return (len(a)>=len(b) if glob else len(a)==len(b)) and A[0]<=B[0] and all(x>=y for x,y in zip(A[1],B[1])) and ((glob and len(a)>len(b)) or A[0]<B[0] or A[1]!=B[1])
    per={a for a in F if not any(dom(b,a,False) for b in F)}
    glob={a for a in F if not any(dom(b,a,True) for b in F)}
    return out,F,per,glob
def status(n,d):return "never" if n==0 else "always" if n==d else "sometimes"
class Test(unittest.TestCase):
    def ok(self,r):
        q=call(r);self.assertEqual(q.returncode,0,q.stderr.decode());return json.loads(q.stdout)
    def refuse(self,r,code="INVALID_INPUT",raw=None):
        q=call(r,raw);self.assertEqual(q.returncode,2,q.stderr.decode());self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],code)
    def check(self,r):
        x=self.ok(r);N=2**len(r["uncertain_cells"]);O=[oracle(r,m) for m in range(N)]
        self.assertEqual(x["completion_count"],N);self.assertEqual(len(x["actual_frontier_receipts"]),N)
        for row in x["subsets"]:
            k=tuple(row["optional_columns"]);v=[o[0][k][1] for o in O]
            lo=[min(z[i] for z in v) for i in range(len(v[0]))];hi=[max(z[i] for z in v) for i in range(len(v[0]))]
            self.assertEqual(row["support_lower"],lo);self.assertEqual(row["support_upper"],hi)
            for i,m in enumerate(row["lower_witness_masks"]):self.assertEqual(v[m][i],lo[i])
            for i,m in enumerate(row["upper_witness_masks"]):self.assertEqual(v[m][i],hi[i])
            counts=[sum(k in o[j] for o in O) for j in (1,2,3)]
            for name,n in zip(("feasibility","per_cardinality_nondominated","global_nondominated"),counts):
                t=row[name];self.assertEqual(t["completion_count"],n);self.assertEqual(t["status"],status(n,N))
                self.assertEqual(t["conditional_among_feasible_status"],status(n,counts[0]) if counts[0] else None)
                j=("feasibility","per_cardinality_nondominated","global_nondominated").index(name)+1
                if n:self.assertIn(k,O[t["positive_witness_mask"]][j])
                else:self.assertIsNone(t["positive_witness_mask"])
                if n<N:self.assertNotIn(k,O[t["negative_witness_mask"]][j])
                else:self.assertIsNone(t["negative_witness_mask"])
                if n<counts[0]:
                    w=t["feasible_negative_witness_mask"];self.assertIn(k,O[w][1]);self.assertNotIn(k,O[w][j])
                else:self.assertIsNone(t["feasible_negative_witness_mask"])
        return x
    def test_aggregate_stratum_counterexample(self):
        x=self.check(fixture());a=next(v for v in x["subsets"] if v["optional_columns"]==["a"]);b=next(v for v in x["subsets"] if v["optional_columns"]==["b"])
        self.assertEqual(a["support_lower"],[2,0]);self.assertEqual(a["support_upper"],[2,1]);self.assertEqual(a["feasibility"]["status"],"sometimes");self.assertEqual(b["feasibility"]["status"],"always");self.assertEqual(b["per_cardinality_nondominated"]["status"],"sometimes")
    def test_absent_null_state_distinct(self):
        x=self.check(fixture());self.assertEqual([c["baseline_state"] for c in x["uncertain_cells"]],["absent","null"])
        self.assertNotIn("marker",json.dumps(x).lower())
    def test_empty_nomination_baseline(self):
        r=fixture();r["uncertain_cells"]=[];x=self.check(r);self.assertEqual(x["completion_count"],1)
    def test_wrong_snapshot_digest(self):
        r=fixture();r["snapshot_sha256"]="0"*64;self.refuse(r,"SNAPSHOT_BINDING")
    def test_known_cell_refused(self):
        r=fixture();r["uncertain_cells"]=[cell("x",0,"a","absent")];self.refuse(r,"AVAILABILITY_GATE")
    def test_wrong_baseline_label(self):
        r=fixture();r["uncertain_cells"][0]["baseline_state"]="null";self.refuse(r,"AVAILABILITY_GATE")
    def test_duplicate_nomination(self):
        r=fixture();r["uncertain_cells"].append(r["uncertain_cells"][0]);self.refuse(r,"AVAILABILITY_GATE")
    def test_unknown_column(self):
        r=fixture();r["uncertain_cells"][0]["column"]="unknown";self.refuse(r,"AVAILABILITY_GATE")
    def test_unknown_stratum_or_row(self):
        r=fixture();r["uncertain_cells"][0]["stratum_id"]="unknown";self.refuse(r,"AVAILABILITY_GATE")
        r=fixture();r["uncertain_cells"][0]["row_index"]=999;self.refuse(r,"AVAILABILITY_GATE")
    def test_disallowed_states(self):
        r=fixture();r["uncertain_cells"][0]["allowed_states"]=["available"];self.refuse(r,"AVAILABILITY_GATE")
    def test_zero_threshold_empty_rows(self):
        s=dict(required_columns=[],candidates=[dict(column="a",cost=0)],strata=[dict(stratum_id="x",minimum_complete=0,rows=[])])
        self.check(wrap(s,[]))
    def test_empty_infeasible(self):
        s=dict(required_columns=[],candidates=[dict(column="a",cost=0)],strata=[dict(stratum_id="x",minimum_complete=1,rows=[])])
        x=self.check(wrap(s,[]));self.assertIsNone(x["subsets"][0]["per_cardinality_nondominated"]["conditional_among_feasible_status"])
    def test_ties_and_typed_observed(self):
        s=dict(required_columns=[],candidates=[dict(column="a",cost=0),dict(column="b",cost=0)],strata=[dict(stratum_id="x",minimum_complete=1,rows=[dict(a=False,b=0),dict(a=0.0,b="")])])
        x=self.check(wrap(s,[]));self.assertTrue(all(v["per_cardinality_nondominated"]["status"]=="always" for v in x["subsets"] if len(v["optional_columns"])==1))
    def test_caps(self):
        r=fixture();r["uncertain_cells"]*=4;self.refuse(r,"AVAILABILITY_GATE")
        self.refuse(None,raw=b" "*524289)
    def test_seeded_oracle(self):
        rng=random.Random(6063)
        for _ in range(40):
            s=dict(required_columns=["r"],candidates=[dict(column="a",cost=rng.randrange(2)),dict(column="b",cost=rng.randrange(2))],strata=[dict(stratum_id=g,minimum_complete=rng.randrange(2),rows=[{c:rng.choice([None,False,0,""]) for c in ("r","a","b") if rng.randrange(3)} for _ in range(2)]) for g in ("x","y")])
            possible=[cell(g["stratum_id"],i,c,"absent" if c not in row else "null") for g in s["strata"] for i,row in enumerate(g["rows"]) for c in ("r","a","b") if c not in row or row[c] is None]
            self.check(wrap(s,rng.sample(possible,min(len(possible),rng.randrange(4)))))
    def test_baseline_counts_preserve_absent_null(self):
        x=self.check(fixture());y=next(g for g in x["baseline_frontier"]["strata"] if g["stratum_id"]=="y")
        a=next(c for c in y["column_counts"] if c["column"]=="a")
        self.assertEqual((a["absent"],a["null"],a["observed"]),(1,1,0))
    def test_work_boundary(self):
        s=dict(required_columns=[],candidates=[dict(column=str(i),cost=i) for i in range(6)],strata=[dict(stratum_id="s",minimum_complete=0,rows=[{}])])
        c=[cell("s",0,str(i),"absent") for i in range(6)];x=self.check(wrap(s,c))
        self.assertEqual((x["completion_count"],len(x["subsets"])),(64,64))
        s["strata"][0]["rows"]=[{}]*128;self.refuse(wrap(s,c),"WORK_CAP")
    def test_duplicate_json(self):self.refuse(None,raw=b'{"snapshot":{},"snapshot":{}}')
    def test_dependency_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"portable_lattice"/"l06";shutil.copytree(P.parent,dest)
            dep=dest/"observed-frontier/observed_frontier.py";dep.write_bytes(dep.read_bytes()+b"\n# tamper")
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"availability-robustness/availability_robustness.py")],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(q.returncode,2);self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH")
    def test_benign_cache_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"portable_lattice"/"l06";shutil.copytree(P.parent,dest)
            dep=dest/"missingness.py";original=dep.read_bytes();first,rest=original.split(b"\n",1)
            marker=b'print("BENIGN_CACHE_MARKER")';changed=marker+b" "*(len(first)-len(marker))+b"\n"+rest
            self.assertEqual(len(changed),len(original));dep.write_bytes(changed);st=dep.stat()
            cache=py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP);self.assertTrue(Path(cache).is_file())
            dep.write_bytes(original);os.utime(dep,ns=(st.st_atime_ns,st.st_mtime_ns))
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"availability-robustness/availability_robustness.py")],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(q.returncode,0,q.stderr.decode());self.assertNotIn(b"BENIGN_CACHE_MARKER",q.stdout+q.stderr);self.assertEqual(json.loads(q.stdout)["completion_count"],4)
if __name__=="__main__":unittest.main()
