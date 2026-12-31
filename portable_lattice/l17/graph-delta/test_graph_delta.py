import copy,json,subprocess,sys,unittest,random,tempfile,shutil,py_compile,os
from pathlib import Path
from collections import deque
P=Path(__file__).resolve().parent
def d(i,kind="external",digest="a"):return dict(dataset_id=i,kind=kind,sha256=digest*64)
def s(i,ins,outs):return dict(step_id=i,inputs=ins,outputs=outs)
def n(t,i):return dict(type=t,id=i)
def key(v):return v["type"],v["id"]
def fixture():
    before=dict(datasets=[d("x"),d("a","generated"),d("b","generated"),d("out","generated"),d("isolated"),d("same")],
                steps=[s("same",["x"],["a"]),s("b",["x"],["b"]),s("join",["a","b"],["out"])])
    after=copy.deepcopy(before)
    after["steps"][0]["step_id"]="replacement"
    after["datasets"][2]["sha256"]="b"*64
    after["datasets"].remove(d("isolated"));after["datasets"].append(d("new"))
    return dict(before=before,after=after,targets=[n("dataset","out"),n("dataset","isolated"),n("dataset","new"),n("step","same"),n("dataset","same")])
def call(r,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(P/"graph_delta.py")],input=raw if raw is not None else json.dumps(r).encode(),capture_output=True)
def graph(g):
    nodes={("dataset",q["dataset_id"]) for q in g["datasets"]}|{("step",q["step_id"]) for q in g["steps"]}
    edges={ (("dataset",v),("step",q["step_id"]),"input") for q in g["steps"] for v in q["inputs"] }|{ (("step",q["step_id"]),("dataset",v),"output") for q in g["steps"] for v in q["outputs"] }
    return nodes,edges
def edge(w):return key(w["from"]),key(w["to"]),w["role"]
def distance(src,target,edges):
    q=deque([(src,0)]);seen={src}
    while q:
        u,k=q.popleft()
        if u==target:return k
        for a,b,_ in edges:
            if a==u and b not in seen:seen.add(b);q.append((b,k+1))
    return None
class Test(unittest.TestCase):
    def ok(self,r):
        q=call(r);self.assertEqual(q.returncode,0,q.stderr.decode());return json.loads(q.stdout)
    def reject(self,r=None,raw=None,code="INVALID_INPUT"):
        q=call(r,raw);self.assertEqual(q.returncode,2);self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],code)
    def check(self,r):
        x=self.ok(r);B,be=graph(r["before"]);A,ae=graph(r["after"])
        self.assertEqual(set(map(key,x["nodes"]["added"])),A-B);self.assertEqual(set(map(key,x["nodes"]["removed"])),B-A)
        self.assertEqual(set(map(edge,x["edges"]["added"])),ae-be);self.assertEqual(set(map(edge,x["edges"]["removed"])),be-ae)
        for row in x["targets"]:
            t=key(row["target"]);sets=[]
            for name,ns,es in (("before",B,be),("after",A,ae)):
                ledger=row[name]
                if t not in ns:self.assertEqual(ledger,dict(status="absent",ancestors=[]));sets.append(set());continue
                self.assertEqual(ledger["status"],"present")
                expected={u:distance(u,t,es) for u in ns if u!=t};expected={u:k for u,k in expected.items() if k is not None}
                actual={key(w["ancestor"]):w["distance_edges"] for w in ledger["ancestors"]};self.assertEqual(actual,expected);sets.append(set(actual))
                for w in ledger["ancestors"]:
                    p=list(map(key,w["path"]));self.assertEqual((p[0],p[-1]),(key(w["ancestor"]),t));self.assertEqual(len(p)-1,w["distance_edges"])
                    self.assertEqual(len(w["edge_roles"]),len(p)-1)
                    self.assertTrue(all((a,b,k) in es for a,b,k in zip(p,p[1:],w["edge_roles"])))
            self.assertEqual(set(map(key,row["ancestors_added"])),sets[1]-sets[0]);self.assertEqual(set(map(key,row["ancestors_removed"])),sets[0]-sets[1])
        return x
    def test_diamond_and_rewired_unchanged_digest(self):
        x=self.check(fixture());out=next(t for t in x["targets"] if t["target"]==n("dataset","out"))
        w=next(w for w in out["before"]["ancestors"] if w["ancestor"]==n("dataset","x"))
        self.assertEqual(w["path"],[n("dataset","x"),n("step","same"),n("dataset","a"),n("step","join"),n("dataset","out")])
        changed=next(v for v in x["dataset_changes"] if v["dataset_id"]=="a")
        self.assertFalse(changed["digest_changed"]);self.assertTrue(changed["producer_changed"])
    def test_typed_node_collision(self):
        x=self.check(fixture());a=next(t for t in x["targets"] if t["target"]==n("dataset","same"));b=next(t for t in x["targets"] if t["target"]==n("step","same"))
        self.assertEqual(a["before"]["ancestors"],[]);self.assertEqual(b["after"]["status"],"absent")
    def test_permutation(self):
        r=fixture();a=self.ok(r)
        for g in (r["before"],r["after"]):
            g["datasets"].reverse();g["steps"].reverse()
            for row in g["steps"]:row["inputs"].reverse();row["outputs"].reverse()
        r["targets"].reverse();self.assertEqual(a,self.ok(r))
    def test_kind_transition(self):
        g=dict(datasets=[d("x")],steps=[]);h=dict(datasets=[d("x","generated")],steps=[s("p",[],["x"])])
        x=self.check(dict(before=g,after=h,targets=[n("dataset","x")]))
        self.assertTrue(x["dataset_changes"][0]["kind_changed"])
    def test_step_rewire_same_id(self):
        r=fixture();r["after"]["steps"][0]["step_id"]="same";r["after"]["steps"][0]["inputs"]=["same"]
        x=self.check(r);self.assertIn("same",[w["step_id"] for w in x["step_changes"]])
    def test_cycle_refused(self):
        r=fixture();r["after"]["steps"][0]["inputs"]=["out"];self.reject(r,code="INVALID_GRAPH")
    def test_orphan_refused(self):
        r=fixture();r["before"]["steps"][0]["inputs"]=["missing"];self.reject(r,code="INVALID_GRAPH")
    def test_multiple_producers_refused(self):
        r=fixture();r["after"]["steps"].append(s("extra",[],["a"]));self.reject(r,code="INVALID_GRAPH")
    def test_unknown_target_refused(self):
        r=fixture();r["targets"].append(n("dataset","notfound"));self.reject(r)
    def test_duplicate_target_refused(self):
        r=fixture();r["targets"].append(r["targets"][0]);self.reject(r)
    def test_empty(self):
        g=dict(datasets=[],steps=[]);self.check(dict(before=g,after=g,targets=[]))
    def test_duplicate_json(self):self.reject(raw=b'{"before":{},"before":{}}')
    def test_caps(self):
        r=fixture();r["before"]["datasets"]=[d(str(i)) for i in range(257)];self.reject(r)
        self.reject(raw=b" "*524289)
    def test_node_boundary(self):
        g=dict(datasets=[d(str(i)) for i in range(256)],steps=[]);self.check(dict(before=g,after=g,targets=[n("dataset","255")]))
    def test_seeded_independent_bfs(self):
        rng=random.Random(1717)
        def gen():
            ds=[d("base")];steps=[]
            for i in range(rng.randrange(1,8)):
                inputs=rng.sample([x["dataset_id"] for x in ds],rng.randrange(min(len(ds),3)+1))
                name=f"g{i}";ds.append(d(name,"generated"));steps.append(s(f"s{i}",inputs,[name]))
            return dict(datasets=ds,steps=steps)
        for i in range(80):
            a,b=gen(),gen();t=[n("dataset",v["dataset_id"]) for v in a["datasets"]]
            self.check(dict(before=a,after=b,targets=t))
    def test_dependency_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"l17";shutil.copytree(P.parent,dest)
            dep=dest/"provenance_dag.py";dep.write_bytes(dep.read_bytes()+b"\n# tamper")
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"graph-delta/graph_delta.py")],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(q.returncode,2);self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH")
    def test_verified_bytes_ignore_benign_cache(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"l17";shutil.copytree(P.parent,dest)
            dep=dest/"provenance_dag.py";original=dep.read_bytes()
            first,rest=original.split(b"\n",1);marker=b'print("BENIGN_CACHE_MARKER")'
            altered=marker+b" "*(len(first)-len(marker))+b"\n"+rest;self.assertEqual(len(altered),len(original))
            dep.write_bytes(altered);st=dep.stat()
            cache=py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP);self.assertTrue(Path(cache).is_file())
            dep.write_bytes(original);os.utime(dep,ns=(st.st_atime_ns,st.st_mtime_ns))
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"graph-delta/graph_delta.py")],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(q.returncode,0);self.assertNotIn(b"BENIGN_CACHE_MARKER",q.stdout+q.stderr);self.assertTrue(json.loads(q.stdout)["graphs_valid"])
    def test_edge_limit_and_boundary(self):
        ds=[d(f"e{i}") for i in range(128)]+[d(f"g{i}","generated") for i in range(8)]
        st=[s(f"s{i}",[f"e{j}" for j in range(127)],[f"g{i}"]) for i in range(8)]
        g=dict(datasets=ds,steps=st);x=self.check(dict(before=g,after=g,targets=[n("dataset","g0")]))
        self.assertEqual(x["edges"]["before_count"],1024)
        g["steps"][0]["inputs"].append("e127");self.reject(dict(before=g,after=g,targets=[]))
    def test_target_limit(self):
        g=dict(datasets=[d(str(i)) for i in range(17)],steps=[])
        self.reject(dict(before=g,after=g,targets=[n("dataset",str(i)) for i in range(17)]))
    def test_common_ancestor_changed_path(self):
        x=self.check(fixture())
        out=next(t for t in x["targets"] if t["target"]==n("dataset","out"))
        v=next(w for w in out["common_ancestor_path_changes"] if w["ancestor"]==n("dataset","x"))
        self.assertEqual((v["before_distance_edges"],v["after_distance_edges"],v["path_changed"]),(4,4,True))
if __name__=="__main__":unittest.main()
