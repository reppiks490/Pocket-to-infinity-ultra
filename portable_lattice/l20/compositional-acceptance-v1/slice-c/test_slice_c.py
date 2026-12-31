import base64,copy,hashlib,itertools,json,subprocess,sys,unittest,tempfile,shutil,py_compile,os
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def stamp(day):return f"2026-01-{day:02d}T00:00:00Z"
def frame(x):b=x.encode("utf-8");return len(b).to_bytes(4,"big")+b
def entry(entity,rev,payload,prev="0"*64,seq=1):
    raw=canon(payload);h=sha(raw)
    value=sha(b"pocket.lattice.l05.payload-chain.v1\x00"+frame(entity)+seq.to_bytes(8,"big")+frame(rev)+len(raw).to_bytes(8,"big")+bytes.fromhex(h)+bytes.fromhex(prev))
    return dict(sequence=seq,revision_id=rev,payload_base64=base64.b64encode(raw).decode(),payload_sha256=h,previous_entry_sha256=prev,entry_sha256=value)
def fixture(intervals=(("0","1"),("1","2"),("2","3")),mismatch=None):
    rows=[];chains=[];before=[];after=[];steps=[]
    for j,(lo,hi) in enumerate(intervals):
        e=chr(97+j);r="r-"+e
        payload=dict(measurement_id="m",window_start=stamp(1),window_end=stamp(2),unit="u",source_id=e,revision_id=r,lower=lo,upper=hi,lineage_input_id="raw-"+e,lineage_input_sha256=sha(e.encode()),lineage_step_id="derive-"+e)
        if mismatch and j==1:payload.update(mismatch)
        rows.append(dict(entity_id=e,revision_id=r,effective_at=stamp(1),recorded_at=stamp(2),payload=payload))
        q=entry(e,r,payload)
        chains.append(dict(entity_id=e,anchor=dict(sequence=0,entry_sha256="0"*64),expected_end=1,entries=[q]))
        before.append(dict(dataset_id=payload["lineage_input_id"],kind="external",sha256=payload["lineage_input_sha256"]))
        after.append(dict(dataset_id=r,kind="generated",sha256=q["payload_sha256"]))
        steps.append(dict(step_id=payload["lineage_step_id"],inputs=[payload["lineage_input_id"]],outputs=[r]))
    # One inaccessible later revision, never included in selected identities.
    future=copy.deepcopy(rows[0]);future.update(revision_id="future-a",recorded_at=stamp(5));future["payload"]["revision_id"]="future-a";rows.append(future)
    return dict(surface=dict(revisions=rows,effective_start=stamp(1),effective_end=stamp(4),known_start=stamp(1),known_end=stamp(6)),effective_at=stamp(2),known_at=stamp(3),chains=chains,before_graph=dict(datasets=before,steps=[]),after_graph=dict(datasets=copy.deepcopy(before)+after,steps=steps),group_id="synthetic-c")
def call(r,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(P/"slice_c.py")],input=raw if raw is not None else json.dumps(r).encode(),capture_output=True)
class Test(unittest.TestCase):
    def ok(self,r):
        q=call(r);self.assertEqual(q.returncode,0,q.stderr.decode());return json.loads(q.stdout)
    def refuse(self,r,code):
        q=call(r);self.assertEqual(q.returncode,2,q.stderr.decode());self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],code)
    def check(self,intervals):
        r=fixture(intervals);x=self.ok(r)
        self.assertEqual(x["families"],["L04","L05","L17","L18"])
        self.assertEqual(x["selected"],[dict(entity_id=chr(97+i),revision_id="r-"+chr(97+i)) for i in range(len(intervals))])
        n=len(intervals);sets=[]
        for k in range(1,n+1):
            for group in itertools.combinations(range(n),k):
                lo=max(Fraction(intervals[i][0]) for i in group);hi=min(Fraction(intervals[i][1]) for i in group)
                if lo<=hi:sets.append((k,tuple(chr(97+i) for i in group),lo,hi))
        m=max(a[0] for a in sets);expected={(g,lo,hi) for k,g,lo,hi in sets if k==m}
        f=x["frontier"];self.assertEqual(f["maximum_compatible_sources"],m)
        actual={(tuple(w["source_ids"]),Fraction(w["lower"]),Fraction(w["upper"])) for w in f["maximum_regions"]}
        self.assertEqual(actual,expected)
        self.assertNotIn("future-a",json.dumps(x))
        for proof,row in zip(x["payload_bindings"],r["chains"]):
            self.assertEqual(proof["payload_sha256"],row["entries"][0]["payload_sha256"])
        return x
    def test_tied_frontier(self):self.check((("0","1"),("1","2"),("2","3")))
    def test_all_intersect(self):self.check((("0","2"),("1","3"),("1","2")))
    def test_disjoint(self):self.check((("0","1"),("2","3")))
    def test_no_selection(self):
        r=fixture();r["known_at"]=stamp(1);self.refuse(r,"SELECTION_GATE")
    def test_cutoff_outside(self):
        r=fixture();r["known_at"]=stamp(6);self.refuse(r,"SELECTION_GATE")
    def test_chain_unanchored(self):
        r=fixture();r["chains"][0]["anchor"]["entry_sha256"]="f"*64;self.refuse(r,"CHAIN_GATE")
    def test_chain_mismatched_bytes(self):
        r=fixture();r["chains"][0]["entries"][0]["payload_base64"]=base64.b64encode(b"wrong").decode();self.refuse(r,"CHAIN_GATE")
    def test_selected_payload_differs_from_chain(self):
        r=fixture();r["surface"]["revisions"][0]["payload"]["lower"]="-1";self.refuse(r,"PAYLOAD_BINDING")
    def test_chain_wrong_revision(self):
        r=fixture();r["chains"][0]["entries"][0]=entry("a","not-selected",r["surface"]["revisions"][0]["payload"]);self.refuse(r,"PAYLOAD_BINDING")
    def test_graph_invalid(self):
        r=fixture();r["after_graph"]["steps"][0]["inputs"]=["notfound"];self.refuse(r,"LINEAGE_GATE")
    def test_graph_wrong_digest(self):
        r=fixture();r["after_graph"]["datasets"][-1]["sha256"]="e"*64;self.refuse(r,"LINEAGE_BINDING")
    def test_graph_wrong_producer(self):
        r=fixture();r["after_graph"]["steps"][0]["step_id"]="unexpected";self.refuse(r,"LINEAGE_BINDING")
    def test_graph_wrong_input(self):
        r=fixture();r["after_graph"]["steps"][0]["inputs"]=["raw-b"];self.refuse(r,"LINEAGE_BINDING")
    def test_context_mismatch(self):self.refuse(fixture(mismatch={"unit":"other"}),"FRONTIER_GATE")
    def test_source_id_mismatch(self):self.refuse(fixture(mismatch={"source_id":"a"}),"PAYLOAD_BINDING")
    def test_independent_tiny_interval_oracle(self):
        candidates=(("0","0"),("0","1"),("1","2"))
        for rows in itertools.product(candidates,repeat=2):self.check(rows)
    def test_ambiguous_surface_coordinate(self):
        r=fixture();row=copy.deepcopy(r["surface"]["revisions"][0]);row["revision_id"]="ambiguous";r["surface"]["revisions"].append(row);self.refuse(r,"SELECTION_GATE")
    def test_duplicate_chain(self):
        r=fixture();r["chains"][1]=copy.deepcopy(r["chains"][0]);self.refuse(r,"CHAIN_GATE")
    def test_multientry_anchored_chain(self):
        r=fixture();c=r["chains"][0];payload=r["surface"]["revisions"][0]["payload"]
        previous=entry("a","older",{"earlier":"supplied but not selected"})
        c["entries"]=[previous,entry("a","r-a",payload,prev=previous["entry_sha256"],seq=2)];c["expected_end"]=2
        q=self.ok(r);self.assertEqual(q["payload_bindings"][0]["sequence"],2);self.assertNotIn("supplied but not selected",json.dumps(q))
    def test_changed_source_digest(self):
        r=fixture();r["after_graph"]["datasets"][0]["sha256"]="f"*64;self.refuse(r,"LINEAGE_BINDING")
    def test_dependency_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=P.parents[3];q=Path(d);shutil.copytree(root/"portable_lattice",q/"portable_lattice")
            dep=q/"portable_lattice/l18/reconcile.py";dep.write_bytes(dep.read_bytes()+b"\n# marker")
            cli=q/P.relative_to(root)/"slice_c.py"
            out=subprocess.run([sys.executable,"-I","-B",str(cli)],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"");self.assertEqual(json.loads(out.stderr)["error"],"DEPENDENCY_MISMATCH")
    def test_verified_l18_source_ignores_benign_cache(self):
        with tempfile.TemporaryDirectory() as d:
            root=P.parents[3];q=Path(d);shutil.copytree(root/"portable_lattice",q/"portable_lattice")
            dep=q/"portable_lattice/l18/reconcile.py";original=dep.read_bytes();first,rest=original.split(b"\n",1)
            mark=b'print("BENIGN_CACHE_MARKER")';changed=mark+b" "*(len(first)-len(mark))+b"\n"+rest
            self.assertEqual(len(changed),len(original));dep.write_bytes(changed);st=dep.stat()
            cache=py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP);self.assertTrue(Path(cache).is_file())
            dep.write_bytes(original);os.utime(dep,ns=(st.st_atime_ns,st.st_mtime_ns))
            cli=q/P.relative_to(root)/"slice_c.py";out=subprocess.run([sys.executable,"-I","-B",str(cli)],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(out.returncode,0,out.stderr.decode());self.assertNotIn(b"BENIGN_CACHE_MARKER",out.stdout+out.stderr)
            self.assertEqual(json.loads(out.stdout)["frontier"]["maximum_compatible_sources"],2)
if __name__=="__main__":unittest.main()
