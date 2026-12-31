import itertools,json,subprocess,sys,unittest,random,tempfile,shutil,py_compile,os
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent
def req(vectors):
    waves=["w1","w2","w3"][:max((len(v) for v in vectors),default=1)]
    ids=[f"id{i}" for i in range(len(vectors))]
    rows=[dict(id=i,wave=w,eligible=s!="I",observed=s=="O") for i,v in zip(ids,vectors) for w,s in zip(waves,v) if s!="U"]
    return dict(baseline_roster=ids,later_waves=waves.copy(),selected_waves=waves.copy(),records=rows)
def call(r,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(P/"retention_bounds.py")],input=raw if raw is not None else json.dumps(r).encode(),capture_output=True)
def outcome(vectors,mode):
    n=d=0
    for s in vectors:
        if mode=="repeat":a,b=s[-1]=="O",s[-1]!="I"
        elif mode=="by_horizon":a,b="O" in s,any(t!="I" for t in s)
        else:a,b=all(t=="O" for t in s),all(t!="I" for t in s)
        n+=a;d+=b
    return n,d
def oracle(vectors,mode):
    patterns=[list(itertools.product(*[("O","M","I") if s=="U" else (s,) for s in v])) for v in vectors]
    results=[outcome(c,mode) for c in itertools.product(*patterns)]
    return results
class Test(unittest.TestCase):
    def ok(self,r):
        q=call(r);self.assertEqual(q.returncode,0,q.stderr.decode());return json.loads(q.stdout)
    def reject(self,r=None,raw=None):
        q=call(r,raw);self.assertEqual(q.returncode,2);self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],"INVALID_INPUT")
    def witness(self,w,vectors,mode):
        self.assertIsNotNone(w)
        rows=[w["completion"][f"id{i}"] for i in range(len(vectors))]
        for prev,row in zip(vectors,rows):
            self.assertEqual(len(prev),len(row))
            self.assertTrue(all(t in "OMI" and (s=="U" or t==s) for s,t in zip(prev,row)))
        n,d=outcome(rows,mode)
        self.assertEqual((w["observed_count"],w["eligible_count"]),(n,d))
        return n,d
    def check(self,vectors):
        x=self.ok(req(vectors))
        for j,h in enumerate(x["horizons"]):
            V=[v[:j+1] for v in vectors]
            for mode,m in h["metrics"].items():
                R=oracle(V,mode)
                counts=[n for n,d in R];ratios=[Fraction(n,d) for n,d in R if d]
                self.assertEqual(m["roster_count_bounds"],[min(counts),max(counts)])
                for k,e in enumerate(("min","max")):
                    n,d=self.witness(m["roster_witnesses"][e],V,mode)
                    self.assertEqual(n,m["roster_count_bounds"][k])
                self.assertEqual(m["roster_fraction_bounds"],[str(Fraction(min(counts),len(V))),str(Fraction(max(counts),len(V)))] if V else None)
                self.assertEqual(m["eligible_ratio_bounds"],[str(min(ratios)),str(max(ratios))] if ratios else None)
                self.assertEqual(m["undefined_eligible_ratio_possible"],any(d==0 for n,d in R))
                for k,e in enumerate(("min","max")):
                    w=m["eligible_ratio_witnesses"][e]
                    if ratios:
                        n,d=self.witness(w,V,mode);self.assertGreater(d,0);self.assertEqual(str(Fraction(n,d)),m["eligible_ratio_bounds"][k])
                    else:self.assertIsNone(w)
                if m["undefined_eligible_ratio_possible"]:
                    n,d=self.witness(m["undefined_witness"],V,mode);self.assertEqual((n,d),(0,0))
                else:self.assertIsNone(m["undefined_witness"])
        return x
    def test_return_not_continuous(self):
        x=self.check(["OMO","OIO","OUO"]);m=x["horizons"][-1]["metrics"]
        self.assertEqual(m["repeat"]["roster_count_bounds"],[3,3])
        self.assertEqual(m["continuous"]["roster_count_bounds"],[0,1])
        self.assertEqual(m["by_horizon"]["roster_count_bounds"],[3,3])
    def test_all_missing(self):self.check(["MMM","MMM"])
    def test_all_ineligible(self):self.check(["III","III"])
    def test_all_unreported(self):self.check(["UUU","UUU"])
    def test_empty_roster(self):self.check([])
    def test_all_unknown_defined_and_undefined(self):
        x=self.check(["U"]);m=x["horizons"][0]["metrics"]["repeat"]
        self.assertEqual(m["eligible_ratio_bounds"],["0","1"]);self.assertTrue(m["undefined_eligible_ratio_possible"])
    def test_only_success_defined(self):
        x=self.check(["OU","IO"]);self.assertEqual(x["horizons"][1]["metrics"]["by_horizon"]["eligible_ratio_bounds"],["1","1"])
    def test_contradiction(self):
        r=req(["O"]);r["records"][0]["eligible"]=False;self.reject(r)
    def test_duplicate_row(self):
        r=req(["O"]);r["records"].append(r["records"][0]);self.reject(r)
    def test_unknown_roster_id(self):
        r=req(["O"]);r["records"][0]["id"]="other";self.reject(r)
    def test_bad_selected_order(self):
        r=req(["OM"]);r["selected_waves"].reverse();self.reject(r)
    def test_unknown_selected_wave(self):
        r=req(["O"]);r["selected_waves"]=["other"];self.reject(r)
    def test_duplicate_json(self):self.reject(raw=b'{"baseline_roster":[],"baseline_roster":[]}')
    def test_caps(self):
        r=req(["U"]*65);self.reject(r);self.reject(raw=b" "*524289)
    def test_exhaustive_two_waves(self):
        for states in itertools.product("OMIU",repeat=2):self.check(["".join(states)])
    def test_seeded_tiny_oracle(self):
        rng=random.Random(1212)
        for _ in range(80):
            n=rng.randrange(1,3);w=rng.randrange(1,4)
            self.check(["".join(rng.choice("OMIU") for _ in range(w)) for i in range(n)])
    def test_selected_subsequence_not_all_declared_waves(self):
        r=req(["OMO"]);r["selected_waves"]=["w1","w3"];x=self.ok(r)
        self.assertEqual(x["horizons"][-1]["metrics"]["continuous"]["roster_count_bounds"],[1,1])
        self.assertEqual(x["known_states"],{"id0":"OO"})
    def test_maximum_roster_and_selected_bound(self):
        r=dict(baseline_roster=[f"id{i}" for i in range(64)],later_waves=[f"w{i}" for i in range(8)],selected_waves=[f"w{i}" for i in range(8)],records=[])
        x=self.ok(r);self.assertEqual(x["horizons"][-1]["metrics"]["continuous"]["roster_count_bounds"],[0,64])
        self.assertEqual(x["horizons"][-1]["metrics"]["continuous"]["eligible_ratio_bounds"],["0","1"])
    def test_dependency_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"l12";shutil.copytree(P.parent,dest)
            dep=dest/"attrition.py";dep.write_bytes(dep.read_bytes()+b"\n# tamper")
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"roster-retention-bounds/retention_bounds.py")],input=json.dumps(req(["U"])).encode(),capture_output=True)
            self.assertEqual(q.returncode,2);self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH")
    def test_verified_bytes_ignore_benign_cached_marker(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"l12";shutil.copytree(P.parent,dest)
            dep=dest/"attrition.py";original=dep.read_bytes()
            first,rest=original.split(b"\n",1);marker=b'print("BENIGN_CACHE_MARKER")'
            altered=marker+b" "*(len(first)-len(marker))+b"\n"+rest
            self.assertEqual(len(altered),len(original))
            dep.write_bytes(altered);st=dep.stat()
            cache=py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
            self.assertTrue(Path(cache).is_file())
            dep.write_bytes(original);os.utime(dep,ns=(st.st_atime_ns,st.st_mtime_ns))
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"roster-retention-bounds/retention_bounds.py")],input=json.dumps(req(["U"])).encode(),capture_output=True)
            self.assertEqual(q.returncode,0);self.assertNotIn(b"BENIGN_CACHE_MARKER",q.stdout+q.stderr)
            self.assertEqual(json.loads(q.stdout)["horizons"][0]["metrics"]["repeat"]["roster_count_bounds"],[0,1])
if __name__=="__main__":unittest.main()
