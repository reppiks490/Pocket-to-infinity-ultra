import copy,hashlib,json,subprocess,sys,unittest,tempfile,shutil,py_compile,os
from pathlib import Path
P=Path(__file__).resolve().parent
def fixture():return json.loads((P/"example.json").read_text())
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def choose(r,id,side):
    for q in r["resolution"]["choices"]:
        if q["key_sha256"]==sha([id]):q["choice"]=side;return
    raise AssertionError("missing fixture conflict")
def call(r,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(P/"slice_b2.py")],input=raw if raw is not None else json.dumps(r).encode(),capture_output=True)
def typed(v):
    if type(v) is float:return ("float",v.hex())
    return ({str:"string",int:"int",bool:"bool",type(None):"null"}[type(v)],v)
def independent_impact(rows,mapping,children,parents):
    mapped={typed(e["source"]):e["target"] for e in mapping["edges"] if e["version"]==mapping["selected_version"]}
    out=[]
    for c in children:
        if "bridge_ref" not in c:out.append(("absent","blocked_upstream",None));continue
        if c["bridge_ref"] is None:out.append(("null","blocked_upstream",None));continue
        b=[r for r in rows if typed(r["bridge_id"])==typed(c["bridge_ref"])]
        if len(b)!=1:out.append(("orphan" if not b else "ambiguous","blocked_upstream",None));continue
        t=[p for p in parents if typed(p["terminal_key"])==typed(mapped[typed(b[0]["source_category"])])]
        if len(t)!=1:out.append(("valid","orphan" if not t else "ambiguous",None));continue
        key=typed(t[0]["terminal_id"])
        if sum(typed(p["terminal_id"])==key for p in parents)!=1:out.append(("valid","valid",None));continue
        out.append(("valid","valid",hashlib.sha256(json.dumps([key],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")).hexdigest()))
    return out
def independent_merge(r):
    # Fixture's typed groups are string IDs. Explicit side-only decisions and
    # conservative nonconflict rule; duplicate occurrence multiplicity retained.
    from collections import Counter
    sides={s:{} for s in ("base","left","right")}
    for s in sides:
        for row in r["resolution"][s]:sides[s].setdefault(row["bridge_id"],Counter())[canon(row)]+=1
    choices={q["key_sha256"]:q["choice"] for q in r["resolution"]["choices"]};result=[]
    for id in sorted(set().union(*(s.keys() for s in sides.values()))):
        b,l,rr=(s.get(id,Counter()) for s in sides.values())
        if l==b==rr:chosen=b
        elif l==rr:chosen=l
        elif l==b:chosen=rr
        elif rr==b:chosen=l
        else:chosen={"base":b,"left":l,"right":rr}[choices[sha([id])]]
        result.extend(json.loads(t) for t,n in chosen.items() for _ in range(n))
    return result
class Test(unittest.TestCase):
    def ok(self,r):
        q=call(r);self.assertEqual(q.returncode,0,q.stderr.decode());return json.loads(q.stdout)
    def refuse(self,r,code):
        q=call(r);self.assertEqual(q.returncode,2,q.stderr.decode());self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],code)
    def check(self,r):
        x=self.ok(r);merged=independent_merge(r)
        self.assertEqual(x["families"],["L02","L08","L07"]);self.assertEqual(x["caller_resolution"]["merged_count"],len(merged))
        for side,rows in (("before",r["resolution"]["base"]),("after",merged)):
            expected=independent_impact(rows,r["mapping"],r["children"],r["parents"])
            actual=[(c[side]["bridge_status"],c[side]["terminal_status"],c[side]["terminal_identity_sha256"]) for c in x["chain_impact"]["children"]]
            self.assertEqual(actual,expected)
            self.assertEqual(x["mass_bindings"][side]["total_rows"],len(rows))
            from collections import Counter
            sources=Counter(typed(row["source_category"]) for row in rows)
            targets={typed(e["source"]):typed(e["target"]) for e in r["mapping"]["edges"]}
            target_counts=Counter(targets[typed(row["source_category"])] for row in rows)
            self.assertEqual({typed(v["category"]):v["count"] for v in x["mass_bindings"][side]["source_counts"]},{typed(v):sources[typed(v)] for v in r["mapping"]["source_vocab"]})
            self.assertEqual({typed(v["category"]):v["count"] for v in x["mass_bindings"][side]["target_counts"]},{typed(v):target_counts[typed(v)] for v in r["mapping"]["target_vocab"]})
        self.assertFalse(x["automatic_choice_performed"]);return x
    def test_choice_caused_path_change(self):
        x=self.check(fixture());c=x["chain_impact"]["children"];self.assertEqual(c[0]["terminal_identity_change"],"changed");self.assertEqual(c[1]["after"]["bridge_status"],"ambiguous");self.assertEqual(c[2]["terminal_identity_change"],"same")
    def test_other_caller_choice_same_target(self):
        r=fixture();choose(r,"b1","right");x=self.check(r);self.assertEqual(x["chain_impact"]["children"][0]["terminal_identity_change"],"same")
    def test_feasible_some_but_caller_choice_infeasible(self):
        r=fixture();choose(r,"b2","right");self.refuse(r,"CALLER_CONSTRAINT_GATE")
    def test_wrong_receipt(self):
        r=fixture();r["resolution"]["receipt_sha256"]="0"*64;self.refuse(r,"RESOLUTION_GATE")
    def test_wrong_group_sha(self):
        r=fixture();r["resolution"]["choices"][0]["group_sha256"]="0"*64;self.refuse(r,"RESOLUTION_GATE")
    def test_missing_choice(self):
        r=fixture();r["resolution"]["choices"].pop();self.refuse(r,"RESOLUTION_GATE")
    def test_ambiguous_mapping(self):
        r=fixture();r["mapping"]["edges"].append(dict(source="A",target="T2",version="v1"));self.refuse(r,"MAPPING_GATE")
    def test_unknown_category(self):
        r=fixture();r["resolution"]["base"][0]["source_category"]="unknown";self.refuse(r,"MAPPING_GATE")
    def test_mass_bound_infeasible(self):
        r=fixture();r["source_bounds"][0]["upper"]=0;self.refuse(r,"MASS_GATE")
    def test_duplicate_child_identity(self):
        r=fixture();r["children"].append(r["children"][0]);self.refuse(r,"CHAIN_GATE")
    def test_terminal_ambiguity_preserved(self):
        r=fixture();r["parents"].append(dict(terminal_key="T2",terminal_id="P3"));x=self.check(r);self.assertEqual(x["chain_impact"]["children"][0]["after"]["terminal_status"],"ambiguous")
    def test_terminal_orphan_preserved(self):
        r=fixture();r["parents"].pop();x=self.check(r);self.assertEqual(x["chain_impact"]["children"][0]["after"]["terminal_status"],"orphan")
    def test_input_binding_digest(self):
        r=fixture();x=self.check(r);self.assertEqual(x["input_sha256"],sha(r))
    def test_distinct_typed_categories(self):
        r=json.loads((P/"typed-test-input.json").read_text());x=self.check(r)
        counts=x["mass_bindings"]["after"]["source_counts"]
        self.assertEqual([type(v["category"]) for v in counts],[int,bool,float])
        self.assertEqual([v["count"] for v in counts],[2,1,1])
    def test_signed_zero_category_refuse(self):
        r=fixture();r["mapping"]["source_vocab"][0]=-0.0;self.refuse(r,"MAPPING_GATE")
    def test_terminal_identity_ambiguity(self):
        r=fixture();r["parents"][1]["terminal_id"]="P1";x=self.check(r)
        self.assertEqual(x["chain_impact"]["children"][0]["after"]["terminal_identity_status"],"ambiguous")
    def test_work_caps(self):
        r=fixture();r["resolution"]["base"]*=22;self.refuse(r,"INVALID_INPUT")
        q=call(None,b" "*524289);self.assertEqual(q.returncode,2);self.assertEqual(q.stdout,b"")
    def test_dependency_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=P.parents[3];q=Path(d);shutil.copytree(root/"portable_lattice",q/"portable_lattice")
            dep=q/"portable_lattice/l02/conflict-feasibility/conflict_feasibility.py";dep.write_bytes(dep.read_bytes()+b"\n# tamper")
            cli=q/P.relative_to(root)/"slice_b2.py";out=subprocess.run([sys.executable,"-I","-B",str(cli)],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"");self.assertEqual(json.loads(out.stderr)["error"],"DEPENDENCY_MISMATCH")
    def test_verified_crosswalk_ignores_benign_cache(self):
        with tempfile.TemporaryDirectory() as d:
            root=P.parents[3];q=Path(d);shutil.copytree(root/"portable_lattice",q/"portable_lattice")
            dep=q/"portable_lattice/l08/crosswalk.py";original=dep.read_bytes();first,rest=original.split(b"\n",1)
            mark=b'print("BENIGN_CACHE_MARKER")';changed=mark+b" "*(len(first)-len(mark))+b"\n"+rest
            self.assertEqual(len(changed),len(original));dep.write_bytes(changed);st=dep.stat();cache=py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP);self.assertTrue(Path(cache).is_file())
            dep.write_bytes(original);os.utime(dep,ns=(st.st_atime_ns,st.st_mtime_ns))
            cli=q/P.relative_to(root)/"slice_b2.py";out=subprocess.run([sys.executable,"-I","-B",str(cli)],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(out.returncode,0,out.stderr.decode());self.assertNotIn(b"BENIGN_CACHE_MARKER",out.stdout+out.stderr);self.assertEqual(json.loads(out.stdout)["family_count"],3)
if __name__=="__main__":unittest.main()
