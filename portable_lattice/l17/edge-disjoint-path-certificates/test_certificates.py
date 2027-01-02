import hashlib,json,copy,itertools,random,subprocess,sys,unittest,importlib.util,tempfile,shutil
from pathlib import Path
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("reviewed_fixture_D",P.parent/"all-path-necessity/all_path.py");D=importlib.util.module_from_spec(spec);spec.loader.exec_module(D)
def dataset(n):return dict(dataset_id=n,kind="generated",sha256=hashlib.sha256(n.encode()).hexdigest())
def step(n,i,o):return dict(step_id=n,inputs=i,outputs=o)
def graph(ds,ss):return dict(datasets=[dataset(x) for x in ds],steps=ss)
def bind(b,a,pairs=None):
 q=dict(before=b,after=a,pairs=pairs or [dict(producer_id="p",target=dict(type="step",id="q"))])
 src=sorted({p["producer_id"] for p in q["pairs"]});targets=[dict(type=t[0],id=t[1]) for t in sorted({(p["target"]["type"],p["target"]["id"]) for p in q["pairs"]})]
 common=dict(before=b,after=a);q["descendant_receipt_sha256"]=D.C.digest(D.C.B.audit(dict(common,changed_producer_ids=src)));q["ancestry_receipt_sha256"]=D.C.digest(D.C.A.audit(dict(common,targets=targets)))
 r=dict(shortest=q,shortest_sha256=D.C.digest(D.C.audit(q)))
 return dict(all_path_request=r,all_path_sha256=D.C.digest(D.audit(r)))
def call(q,entry=None):return subprocess.run([sys.executable,"-I","-B",str(entry or P/"edge_disjoint.py")],input=D.C.canon(q),capture_output=True)
def key(x):return x["type"],x["id"]
def edges(g):
 ns={("step",s["step_id"]) for s in g["steps"]}|{("dataset",d["dataset_id"]) for d in g["datasets"]}
 ee=set()
 for s in g["steps"]:
  u=("step",s["step_id"]);ee.update((("dataset",x),u) for x in s["inputs"]);ee.update((u,("dataset",x)) for x in s["outputs"])
 return ns,ee
def oracle(g,s,t):
 ns,es=edges(g)
 if s not in ns or t not in ns:return 0,0
 paths=[]
 def go(p):
  if p[-1]==t:paths.append(set(zip(p,p[1:])));return
  for a,b in es:
   if a==p[-1]:go(p+[b])
 go([s]);best=0
 def pack(i,used,count):
  nonlocal best
  best=max(best,count)
  for j in range(i,len(paths)):
   if paths[j].isdisjoint(used):pack(j+1,used|paths[j],count+1)
 pack(0,set(),0)
 others=sorted(ns-{s,t});cut=min(sum(u in side and v not in side for u,v in es) for z in range(1<<len(others)) for side in [{s}|{others[i] for i in range(len(others)) if z>>i&1}])
 assert best==cut
 return best,len(paths)
class Test(unittest.TestCase):
 def check(self,r):
  p=call(r);self.assertEqual(p.returncode,0,p.stderr);x=json.loads(p.stdout)
  for pair in x["pairs"]:
   for side in ("before","after"):
    g=r["all_path_request"]["shortest"][side];s=("step",pair["producer_id"]);t=key(pair["target"]);best,count=oracle(g,s,t);y=pair[side];self.assertEqual(y["edge_disjoint_path_count"],str(best));self.assertEqual(y["all_path_count"],str(count))
    if y["certificate"] is None:continue
    ns,es=edges(g);z=y["certificate"];used=set()
    for po in z["edge_disjoint_paths"]:
     path=list(map(key,po));self.assertEqual(path[0],s);self.assertEqual(path[-1],t);pe=set(zip(path,path[1:]));self.assertTrue(pe<=es and not pe&used);used|=pe
    S=set(map(key,z["source_side_nodes"]));self.assertIn(s,S);self.assertNotIn(t,S);cross={(key(a["from"]),key(a["to"])) for a in z["crossing_edges"]};self.assertEqual(cross,{(u,v) for u,v in es if u in S and v not in S});self.assertEqual(len(cross),best)
  return x
 def test_equal_all_paths_different_disjoint(self):
  before=graph(["A","B","X","Y"],[step("p",[],["A","B"]),step("x",["A"],["X"]),step("y",["A"],["Y"]),step("q",["B","X","Y"],[])])
  after=graph(["A","B","X"],[step("p",[],["A","B","X"]),step("q",["A","B","X"],[])])
  x=self.check(bind(before,after))["pairs"][0];self.assertEqual(x["before"]["all_path_count"],"3");self.assertEqual(x["after"]["all_path_count"],"3");self.assertEqual(x["before"]["edge_disjoint_path_count"],"2");self.assertEqual(x["after"]["edge_disjoint_path_count"],"3")
 def test_residual_reroute(self):
  g=graph(["A","B","X","Y"],[step("p",[],["A","B"]),step("x",["A","B"],["X"]),step("y",["A"],["Y"]),step("q",["X","Y"],[])])
  x=self.check(bind(g,g))["pairs"][0];self.assertEqual(x["before"]["edge_disjoint_path_count"],"2");self.assertGreater(x["before"]["certificate"]["residual_reverse_steps"],0)
 def test_absent_unreachable(self):
  b=graph(["A","B"],[step("p",[],["A"]),step("q",[],["B"])])
  a=graph(["A"],[step("p",[],["A"])])
  x=self.check(bind(b,a))["pairs"][0];self.assertEqual(x["before"]["status"],"unreachable");self.assertEqual(x["after"]["status"],"target_absent");self.assertIsNone(x["after"]["certificate"])
 def test_typed_collision(self):
  g=graph(["p","q"],[step("p",[],["p"]),step("q",["p"],["q"])])
  self.check(bind(g,g,[dict(producer_id="p",target=dict(type="dataset",id="q")),dict(producer_id="p",target=dict(type="step",id="q"))]))
 def test_full_64_node_124_edge_control(self):
  ds=["d"+str(i).zfill(2) for i in range(62)];g=graph(ds,[step("p",[],ds),step("q",ds,[])])
  r=bind(g,g);p=call(r);self.assertEqual(p.returncode,0,p.stderr);x=json.loads(p.stdout)["pairs"][0]["before"];self.assertEqual(x["edge_disjoint_path_count"],"62");self.assertEqual(len(x["certificate"]["crossing_edges"]),62)
 def test_tamper_refused_before_activation(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(P.parents[2]/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l17/edge-disjoint-path-certificates/edge_disjoint.py";target=root/"portable_lattice/l17/all-path-necessity/all_path.py";marker=root/"marker"
   target.write_bytes(target.read_bytes()+("\nfrom pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode())
   q=call({},entry=entry);self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH");self.assertFalse(marker.exists())
 def test_seeded_oracle(self):
  rng=random.Random(22)
  for _ in range(18):
   def make():
    ds=["a","b"];ss=[step("p",[],ds.copy())]
    for k in range(2):
     new="x"+str(k);ins=[x for x in ds if rng.randrange(2)];ss.append(step("s"+str(k),ins,[new]));ds.append(new)
    ss.append(step("q",[x for x in ds if rng.randrange(2)],[]));return graph(ds,ss)
   self.check(bind(make(),make()))
 def test_permutation_and_receipt_refusal(self):
  g=graph(["A","B"],[step("p",[],["A","B"]),step("q",["A","B"],[])])
  r=bind(g,g);a=self.check(r)
  g["datasets"].reverse();g["steps"].reverse()
  for s in g["steps"]:s["inputs"].reverse();s["outputs"].reverse()
  b=self.check(bind(g,g));self.assertEqual(a["pairs"],b["pairs"])
  r["all_path_sha256"]="0"*64;p=call(r);self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
if __name__=="__main__":unittest.main()
