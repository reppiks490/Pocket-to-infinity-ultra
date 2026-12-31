import itertools,json,random,subprocess,sys,unittest,tempfile,shutil,py_compile,os
from pathlib import Path
P=Path(__file__).resolve().parent
def ts(n):return f"2026-01-01T00:00:{n:02d}Z"
def req(ranges,n=6,step=1):
    return dict(start=ts(0),end=ts(n),step_seconds=step,observations=[dict(id=f"o{i}",earliest=ts(a),end_exclusive=ts(b)) for i,(a,b) in enumerate(ranges)])
def call(r,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(P/"occupancy_bounds.py")],input=raw if raw is not None else json.dumps(r).encode(),capture_output=True)
def oracle(ranges,n,step):
    edges=[{j for j,t in enumerate(range(0,n,step)) if a<=t<b} for a,b in ranges]
    if any(not e for e in edges):return edges,None
    values=[len(set(assignment)) for assignment in itertools.product(*edges)]
    return edges,[min(values),max(values)]
class Test(unittest.TestCase):
    def ok(self,r):
        q=call(r);self.assertEqual(q.returncode,0,q.stderr.decode());return json.loads(q.stdout)
    def reject(self,r=None,raw=None):
        q=call(r,raw);self.assertEqual(q.returncode,2);self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],"INVALID_INPUT")
    def check(self,ranges,n,step):
        x=self.ok(req(ranges,n,step));edges,bounds=oracle(ranges,n,step)
        self.assertEqual(x["conditional_feasible"],bounds is not None)
        self.assertEqual(x["conditional_distinct_occupancy_bounds"],bounds)
        self.assertFalse(x["actual_timestamps_inferred"])
        self.assertEqual([set(o["feasible_bucket_indices"]) for o in x["upstream"]["observations"]],edges)
        if bounds is None:
            self.assertEqual(x["empty_feasible_observation_ids"],[f"o{i}" for i,e in enumerate(edges) if not e]);self.assertIsNone(x["minimum_certificate"]);self.assertIsNone(x["maximum_certificate"])
        else:
            for name,k in (("minimum_certificate",bounds[0]),("maximum_certificate",bounds[1])):
                c=x[name];assign=c["hypothetical_assignment"]
                self.assertEqual({a["observation_id"] for a in assign},{f"o{i}" for i in range(len(edges))});self.assertEqual(len(assign),len(edges))
                self.assertTrue(all(a["bucket_index"] in edges[int(a["observation_id"][1:])] for a in assign))
                self.assertEqual(len({a["bucket_index"] for a in assign}),k)
            c=x["minimum_certificate"];selected=set(c["stabbing_bucket_indices"])
            self.assertTrue(all(selected&e for e in edges));self.assertEqual(len(selected),bounds[0])
            disjoint=[edges[int(i[1:])] for i in c["pairwise_disjoint_observation_ids"]]
            self.assertEqual(len(disjoint),bounds[0]);self.assertTrue(all(not (a&b) for a,b in itertools.combinations(disjoint,2)))
            self.assertEqual(x["upstream"]["maximum_distinct_coverage"],bounds[1])
        return x
    def test_overlapping(self):self.check([(0,3),(1,4),(2,5)],5,1)
    def test_hall_bottleneck(self):
        x=self.check([(0,1),(0,1),(0,1),(1,4)],4,1);self.assertEqual(x["conditional_distinct_occupancy_bounds"],[2,2]);self.assertEqual(x["upstream"]["hall_bottleneck"]["deficiency"],2)
    def test_multiple_optima(self):self.check([(0,4),(0,4)],4,1)
    def test_disjoint_and_touching(self):self.check([(0,2),(2,4),(4,6)],6,2)
    def test_offgrid_or_outside_infeasible(self):
        x=self.check([(1,2),(0,1),(6,7)],6,2);self.assertFalse(x["conditional_feasible"]);self.assertGreater(x["upstream"]["maximum_distinct_coverage"],0)
    def test_degenerate_exact(self):self.check([(0,1),(0,1),(2,3),(4,5)],6,2)
    def test_empty(self):
        self.check([],0,1);self.check([],6,1);self.check([(0,1)],0,1)
    def test_invalid_range(self):self.reject(req([(1,1)]))
    def test_invalid_step(self):
        for v in (0,True,-1,1.5):
            r=req([]);r["step_seconds"]=v;self.reject(r)
    def test_duplicate_id(self):
        r=req([(0,2),(1,2)]);r["observations"][1]["id"]="o0";self.reject(r)
    def test_duplicate_json(self):self.reject(raw=b'{"start":1,"start":2}')
    def test_caps(self):
        self.reject(req([(0,1)]*65));r=req([]);r["end"]="2026-01-01T00:01:05Z";self.reject(r);self.reject(raw=b" "*262145)
    def test_64_boundary(self):
        r=req([(0,59)]*64);r["end"]="2026-01-01T00:01:04Z";x=self.ok(r);self.assertEqual(x["conditional_distinct_occupancy_bounds"],[1,59])
    def test_exhaustive_small(self):
        intervals=[(a,b) for a in range(3) for b in range(a+1,4)]
        for r in itertools.product(intervals,repeat=2):self.check(list(r),3,1)
    def test_seeded_oracle(self):
        rng=random.Random(303)
        for _ in range(120):
            n=rng.randrange(0,7);step=rng.randrange(1,4);rs=[]
            for i in range(rng.randrange(0,7)):
                a=rng.randrange(0,7);rs.append((a,rng.randrange(a+1,8)))
            self.check(rs,n,step)
    def test_dependency_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"portable_lattice"/"l03";shutil.copytree(P.parent,dest)
            dep=dest/"uncertain-grid/uncertain_grid.py";dep.write_bytes(dep.read_bytes()+b"\\n# tamper")
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"occupancy-bounds/occupancy_bounds.py")],input=json.dumps(req([(0,1)])).encode(),capture_output=True)
            self.assertEqual(q.returncode,2);self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH")
    def test_verified_root_ignores_benign_cache(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"portable_lattice"/"l03";shutil.copytree(P.parent,dest)
            dep=dest/"grid_coverage.py";original=dep.read_bytes();first,rest=original.split(b"\n",1);marker=b'print("BENIGN_CACHE_MARKER")'
            changed=marker+b" "*(len(first)-len(marker))+b"\n"+rest;self.assertEqual(len(changed),len(original))
            dep.write_bytes(changed);st=dep.stat();cache=py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP);self.assertTrue(Path(cache).is_file())
            dep.write_bytes(original);os.utime(dep,ns=(st.st_atime_ns,st.st_mtime_ns))
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"occupancy-bounds/occupancy_bounds.py")],input=json.dumps(req([(0,1)])).encode(),capture_output=True)
            self.assertEqual(q.returncode,0,q.stderr.decode());self.assertNotIn(b"BENIGN_CACHE_MARKER",q.stdout+q.stderr);self.assertEqual(json.loads(q.stdout)["conditional_distinct_occupancy_bounds"],[1,1])
if __name__=="__main__":unittest.main()
