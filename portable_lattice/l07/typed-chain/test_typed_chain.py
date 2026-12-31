import copy,itertools,json,subprocess,sys,unittest,random,tempfile,shutil,py_compile,os
from pathlib import Path
P=Path(__file__).resolve().parent
def req(children,bridges,parents):
    return dict(children=children,bridges=bridges,parents=parents,child_keys=["a","b"],bridge_keys=["x","y"],bridge_parent_keys=["u","v"],parent_keys=["p","q"])
def child(a,b):return dict(a=a,b=b)
def bridge(x,y,u,v):return dict(x=x,y=y,u=u,v=v)
def parent(p,q):return dict(p=p,q=q)
def fixture():
    return req([child(1,"A"),child(True,"A"),child(1.0,"A"),child(-0.0,"A"),child(0.0,"A"),child(2,"B"),child(3,"C"),child(8,"Z"),{"a":1},child(None,"A")],
               [bridge(1,"A","T",1),bridge(True,"A","T",True),bridge(1.0,"A","T",1.0),bridge(-0.0,"A","T",-0.0),bridge(0.0,"A","T",0.0),bridge(2,"B","T",1),bridge(2,"B","T",True),bridge(3,"C","T","unknown"),{"x":9,"y":"K","u":"T"}],
               [parent("T",1),parent("T",True),parent("T",1.0),parent("T",-0.0),parent("T",0.0)])
def call(r,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(P/"typed_chain.py")],input=raw if raw is not None else json.dumps(r).encode(),capture_output=True)
def token(v):
    if type(v) is float:return ("real",v.hex())
    return (type(v).__name__,v)
def row_key(row,fields):
    if any(k not in row for k in fields):return "absent",None
    if any(row[k] is None for k in fields):return "null",None
    return None,tuple(token(row[k]) for k in fields)
def lookup(row,keys,targets,targetkeys):
    err,key=row_key(row,keys)
    if err:return err,None
    matches=[i for i,t in enumerate(targets) if row_key(t,targetkeys)==(None,key)]
    return ("orphan",None) if not matches else ("ambiguous",None) if len(matches)>1 else ("valid",matches[0])
def oracle(r):
    second=[lookup(b,r["bridge_parent_keys"],r["parents"],r["parent_keys"]) for b in r["bridges"]]
    first=[lookup(c,r["child_keys"],r["bridges"],r["bridge_keys"]) for c in r["children"]]
    out=[]
    for i,(s,b) in enumerate(first):
        t,p=second[b] if s=="valid" else ("blocked_upstream",None)
        out.append(dict(child_index=i,bridge_status=s,bridge_index=b,terminal_status=t,terminal_parent_index=p))
    return first,second,out
class Test(unittest.TestCase):
    def ok(self,r):
        q=call(r);self.assertEqual(q.returncode,0,q.stderr.decode());return json.loads(q.stdout)
    def refuse(self,r=None,raw=None):
        q=call(r,raw);self.assertEqual(q.returncode,2);self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],"INVALID_INPUT")
    def check(self,r):
        q=self.ok(r);f,s,t=oracle(r)
        self.assertEqual(q["child_traces"],t)
        self.assertEqual([(x["status"],x.get("parent_index")) for x in q["hop_child_bridge"]["children"]],f)
        self.assertEqual([(x["status"],x.get("parent_index")) for x in q["hop_bridge_parent"]["children"]],s)
        self.assertEqual(q["counts"]["terminal_resolved"],sum(x["terminal_status"]=="valid" for x in t))
        self.assertEqual(q["counts"]["total_children"],len(t))
        return q
    def test_typed_fixture(self):
        q=self.check(fixture());self.assertEqual(q["counts"]["terminal_resolved"],5)
        self.assertEqual([x["terminal_parent_index"] for x in q["child_traces"][:5]],list(range(5)))
    def test_duplicate_bridge_diff_targets_blocks(self):
        q=self.check(req([child(1,2)],[bridge(1,2,4,5),bridge(1,2,6,7)],[parent(4,5),parent(6,7)]))
        self.assertEqual(q["child_traces"][0]["terminal_status"],"blocked_upstream");self.assertIsNone(q["child_traces"][0]["bridge_index"])
    def test_duplicate_terminal(self):
        q=self.check(req([child(1,2)],[bridge(1,2,4,5)],[parent(4,5),parent(4,5)]));self.assertEqual(q["child_traces"][0]["terminal_status"],"ambiguous");self.assertIsNone(q["child_traces"][0]["terminal_parent_index"])
    def test_terminal_null_absent(self):
        q=self.check(req([child(1,2),child(2,1)],[{"x":1,"y":2,"u":None,"v":5},{"x":2,"y":1,"u":4}],[]));self.assertEqual([x["terminal_status"] for x in q["child_traces"]],["null","absent"])
    def test_ordered_composite(self):
        r=req([child(1,2)],[bridge(2,1,4,5)],[parent(4,5)]);self.assertEqual(self.check(r)["child_traces"][0]["bridge_status"],"orphan")
        r["child_keys"]=["b","a"];self.assertEqual(self.check(r)["child_traces"][0]["terminal_status"],"valid")
    def test_empty(self):
        self.check(req([],[],[]));self.check(req([child(1,2)],[],[]));self.check(req([], [bridge(1,2,3,4)],[]))
    def test_unreachable_bridge_preserved(self):
        q=self.check(req([], [bridge(1,2,3,4)],[]));self.assertEqual(q["hop_bridge_parent"]["children"][0]["status"],"orphan")
    def test_no_joined_payload(self):
        r=fixture();r["children"][0]["payload"]="unique sentinel";q=self.check(r);self.assertNotIn("unique sentinel",json.dumps(q))
    def test_invalid_arity(self):
        r=fixture();r["child_keys"]=["a"];self.refuse(r)
    def test_duplicate_key_fields(self):
        r=fixture();r["parent_keys"]=["p","p"];self.refuse(r)
    def test_invalid_nested_payload(self):
        r=fixture();r["bridges"][-1]["payload"]={};self.refuse(r)
    def test_invalid_number(self):
        r=fixture();r["parents"][0]["p"]=2**53;self.refuse(r)
    def test_duplicate_json(self):self.refuse(raw=b'{"children":[],"children":[]}')
    def test_caps(self):
        r=req([child(1,2)]*257,[],[]);self.refuse(r);self.refuse(raw=b" "*524289)
    def test_256_row_boundary(self):
        r=req([child(i,0) for i in range(256)],[bridge(i,0,i,1) for i in range(256)],[parent(i,1) for i in range(256)]);self.assertEqual(self.check(r)["counts"]["terminal_resolved"],256)
    def test_independent_seeded_oracle(self):
        rng=random.Random(707);values=[None,False,True,0,1,0.0,-0.0,1.0,"1","x"]
        def row(fields):
            return {k:rng.choice(values) for k in fields if rng.random()>.2}
        for _ in range(100):
            r=req([row(["a","b"]) for i in range(rng.randrange(7))],[row(["x","y","u","v"]) for i in range(rng.randrange(7))],[row(["p","q"]) for i in range(rng.randrange(7))]);self.check(r)
    def test_dependency_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"l07";shutil.copytree(P.parent,dest)
            dep=dest/"foreign_key_audit.py";dep.write_bytes(dep.read_bytes()+b"\n# tamper")
            q=subprocess.run([sys.executable,"-I","-B",str(dest/"typed-chain/typed_chain.py")],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(q.returncode,2);self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH")
    def test_absent_precedes_null(self):
        r=req([{"a":None}],[{"x":None,"u":None}],[{"p":None}]);q=self.check(r)
        self.assertEqual(q["child_traces"][0]["bridge_status"],"absent")
        self.assertEqual(q["hop_bridge_parent"]["children"][0]["status"],"absent")
    def test_same_verified_bytes_ignore_cached_benign_marker(self):
        # Build a timestamp-valid cache in a disposable synthetic fixture.
        # The only alteration is a benign print replacing the docstring.
        # Restore exact original bytes and mtime before launching entrypoint.
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"l07";shutil.copytree(P.parent,dest)
            dep=dest/"foreign_key_audit.py";original=dep.read_bytes()
            first,rest=original.split(b"\n",1)
            marker=b'print("BENIGN_CACHE_MARKER")'
            altered=marker+b" "*(len(first)-len(marker))+b"\n"+rest
            self.assertEqual(len(altered),len(original))
            dep.write_bytes(altered);st=dep.stat()
            cache=py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
            self.assertTrue(Path(cache).is_file())
            dep.write_bytes(original);os.utime(dep,ns=(st.st_atime_ns,st.st_mtime_ns))
            self.assertEqual(dep.read_bytes(),original)
            proc=subprocess.run([sys.executable,"-I","-B",str(dest/"typed-chain/typed_chain.py")],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(proc.returncode,0,proc.stderr.decode())
            self.assertNotIn(b"BENIGN_CACHE_MARKER",proc.stdout+proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["counts"]["terminal_resolved"],5)
if __name__=="__main__":unittest.main()
