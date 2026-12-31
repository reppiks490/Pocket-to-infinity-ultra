import itertools,json,subprocess,sys,unittest,random,tempfile,shutil,py_compile,os
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent
def req(vectors,groups=()):
    waves=[f"w{i+1}" for i in range(max((len(v) for v in vectors),default=1))]
    ids=[f"id{i}" for i in range(len(vectors))]
    rows=[dict(id=i,wave=w,eligible=s!="I",observed=s=="O") for i,v in zip(ids,vectors) for w,s in zip(waves,v) if s!="U"]
    return dict(panel=dict(baseline_roster=ids,later_waves=waves.copy(),selected_waves=waves.copy(),records=rows),equality_groups=[dict(group_id=f"g{j}",cells=[dict(id=ids[i],wave=waves[k]) for i,k in cells]) for j,cells in enumerate(groups)])
def call(r,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(P/"coupled_retention.py")],input=raw if raw is not None else json.dumps(r).encode(),capture_output=True)
def outcome(vectors,mode):
    n=d=0
    for s in vectors:
        if mode=="repeat":a,b=s[-1]=="O",s[-1]!="I"
        elif mode=="by_horizon":a,b="O" in s,any(t!="I" for t in s)
        else:a,b=all(t=="O" for t in s),all(t!="I" for t in s)
        n+=a;d+=b
    return n,d
def enumerate_all(vectors,groups):
    U=[(i,j) for i,v in enumerate(vectors) for j,s in enumerate(v) if s=="U"]
    all_rows=[];coupled=[]
    for choice in itertools.product("OMI",repeat=len(U)):
        v=[list(s) for s in vectors]
        for (i,j),s in zip(U,choice):v[i][j]=s
        all_rows.append(v)
        if all(len({v[i][j]!="I" for i,j in g})==1 for g in groups):coupled.append(v)
    return all_rows,coupled
class Test(unittest.TestCase):
    def ok(self,r):
        q=call(r);self.assertEqual(q.returncode,0,q.stderr.decode());return json.loads(q.stdout)
    def reject(self,r=None,raw=None,code="INVALID_INPUT"):
        q=call(r,raw);self.assertEqual(q.returncode,2,q.stderr.decode());self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],code)
    def witness(self,w,vectors,groups,mode,j):
        self.assertIsNotNone(w);v=[w["completion"][f"id{i}"] for i in range(len(vectors))]
        for known,actual in zip(vectors,v):
            self.assertEqual(len(known),len(actual));self.assertTrue(all(b in "OMI" and (a=="U" or a==b) for a,b in zip(known,actual)))
        self.assertTrue(all(len({v[i][k]!="I" for i,k in g})==1 for g in groups))
        n,d=outcome([s[:j+1] for s in v],mode);self.assertEqual((n,d),(w["observed_count"],w["eligible_count"]));return n,d
    def check(self,vectors,groups=()):
        x=self.ok(req(vectors,groups));U,C=enumerate_all(vectors,groups)
        self.assertEqual(x["independent_completion_count"],len(U));self.assertEqual(x["coupled_completion_count"],len(C))
        for j,h in enumerate(x["horizons"]):
            for mode,metric in h["metrics"].items():
                A=[outcome([r[:j+1] for r in v],mode) for v in U]
                B=[outcome([r[:j+1] for r in v],mode) for v in C]
                for tag,values in (("independent",A),("coupled",B)):
                    q=metric[tag];counts=[n for n,d in values];rates=[Fraction(n,d) for n,d in values if d]
                    self.assertEqual(q["roster_count_bounds"],[min(counts),max(counts)])
                    self.assertEqual(q["roster_fraction_bounds"],[str(Fraction(min(counts),len(vectors))),str(Fraction(max(counts),len(vectors)))] if vectors else None)
                    self.assertEqual(q["eligible_ratio_bounds"],[str(min(rates)),str(max(rates))] if rates else None)
                    self.assertEqual(q["undefined_eligible_ratio_possible"],any(d==0 for n,d in values))
                    self.assertEqual({tuple(p) for p in q["joint_support_pairs"]},set(values))
                    self.assertEqual(q["eligible_count_bounds"],[min(d for n,d in values),max(d for n,d in values)])
                b=metric["coupled"]
                self.assertEqual({tuple(p) for p in metric["excluded_joint_support_pairs"]},set(A)-set(B))
                for k,e in enumerate(("min","max")):
                    n,d=self.witness(b["roster_witnesses"][e],vectors,groups,mode,j);self.assertEqual(n,b["roster_count_bounds"][k])
                    n,d=self.witness(b["eligible_count_witnesses"][e],vectors,groups,mode,j);self.assertEqual(d,b["eligible_count_bounds"][k])
                    w=b["eligible_ratio_witnesses"][e]
                    if b["eligible_ratio_bounds"] is None:self.assertIsNone(w)
                    else:
                        n,d=self.witness(w,vectors,groups,mode,j);self.assertGreater(d,0);self.assertEqual(str(Fraction(n,d)),b["eligible_ratio_bounds"][k])
                if b["undefined_eligible_ratio_possible"]:self.assertEqual(self.witness(b["undefined_witness"],vectors,groups,mode,j),(0,0))
                else:self.assertIsNone(b["undefined_witness"])
        return x
    def test_tightened_ratio(self):
        x=self.check(["OM","OU","MU"],[[(1,1),(2,1)]])
        m=x["horizons"][-1]["metrics"]["continuous"];self.assertEqual(m["independent"]["eligible_ratio_bounds"],["0","1/2"]);self.assertEqual(m["coupled"]["eligible_ratio_bounds"],["0","1/3"])
    def test_disjoint_groups(self):self.check(["UU","UU"],[[(0,0),(0,1)],[(1,0),(1,1)]])
    def test_overlapping_transitive(self):
        x=self.check(["UU","UU"],[[(0,0),(0,1)],[(0,1),(1,0)]]);self.assertEqual(x["coupled_completion_count"],27)
    def test_equal_repeated_group_different_id(self):self.check(["UU"],[[(0,0),(0,1)],[(0,0),(0,1)]])
    def test_no_groups_matches(self):self.check(["OU","UM"])
    def test_empty_and_zero(self):
        self.check([]);self.check(["II","II"]);self.check(["MM","MM"])
    def test_all_unknown(self):self.check(["UU","UU"],[[(0,0),(1,1)]])
    def test_known_cell_refused(self):
        r=req(["OU"],[[(0,0),(0,1)]]);self.reject(r,code="COUPLING_GATE")
    def test_duplicate_cell_refused(self):
        r=req(["UU"],[[(0,0),(0,0)]]);self.reject(r,code="COUPLING_GATE")
    def test_conflicting_group_mapping_refused(self):
        r=req(["UU","UU"],[[(0,0),(0,1)],[(1,0),(1,1)]]);r["equality_groups"][1]["group_id"]="g0";self.reject(r,code="COUPLING_GATE")
    def test_unknown_cell_refused(self):
        r=req(["UU"],[[(0,0),(0,1)]]);r["equality_groups"][0]["cells"][1]["id"]="outside";self.reject(r,code="COUPLING_GATE")
    def test_unknown_selected_wave_refused(self):
        r=req(["UU"],[[(0,0),(0,1)]]);r["panel"]["selected_waves"]=["w1"];self.reject(r,code="COUPLING_GATE")
    def test_contradictory_record(self):
        r=req(["O"]);r["panel"]["records"][0]["eligible"]=False;self.reject(r)
    def test_caps(self):
        self.reject(req(["UUU"]*3),code="COUPLING_GATE");self.reject(raw=b" "*524289)
    def test_eight_unknown_boundary(self):
        x=self.check(["UU","UU","UU","UU"],[[(0,0),(0,1),(1,0),(1,1),(2,0),(2,1),(3,0),(3,1)]]);self.assertEqual(x["coupled_completion_count"],257)
    def test_seeded_oracle(self):
        rng=random.Random(12122)
        for _ in range(70):
            vectors=["".join(rng.choice("OMIU") for _ in range(3)) for _ in range(2)]
            U=[(i,j) for i,v in enumerate(vectors) for j,s in enumerate(v) if s=="U"]
            groups=[rng.sample(U,2) for _ in range(rng.randrange(0,4))] if len(U)>=2 else []
            self.check(vectors,groups)
    def test_ungrouped_eight_unknown_bound(self):
        x=self.check(["UU","UU","UU","UU"]);self.assertEqual(x["coupled_completion_count"],6561)
    def test_dependency_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"portable_lattice"/"l12";shutil.copytree(P.parent,dest)
            dep=dest/"attrition.py";dep.write_bytes(dep.read_bytes()+b"\n# tamper")
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"coupled-retention/coupled_retention.py")],input=json.dumps(req(["U"])).encode(),capture_output=True)
            self.assertEqual(q.returncode,2);self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH")
    def test_benign_cache_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"portable_lattice"/"l12";shutil.copytree(P.parent,dest)
            dep=dest/"attrition.py";original=dep.read_bytes();first,rest=original.split(b"\n",1)
            marker=b'print("BENIGN_CACHE_MARKER")';changed=marker+b" "*(len(first)-len(marker))+b"\n"+rest
            self.assertEqual(len(changed),len(original));dep.write_bytes(changed);st=dep.stat();cache=py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP);self.assertTrue(Path(cache).is_file())
            dep.write_bytes(original);os.utime(dep,ns=(st.st_atime_ns,st.st_mtime_ns))
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"coupled-retention/coupled_retention.py")],input=json.dumps(req(["U"])).encode(),capture_output=True)
            self.assertEqual(q.returncode,0,q.stderr.decode());self.assertNotIn(b"BENIGN_CACHE_MARKER",q.stdout+q.stderr);self.assertEqual(json.loads(q.stdout)["coupled_completion_count"],3)
if __name__=="__main__":unittest.main()
