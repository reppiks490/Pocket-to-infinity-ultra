import hashlib,itertools,json,random,subprocess,sys,unittest,tempfile,shutil
from pathlib import Path
P=Path(__file__).resolve().parent
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q):return subprocess.run([sys.executable,"-I","-B",str(path)],input=canon(q),capture_output=True,timeout=180)
def invoke(path,q):
 p=call(path,q);assert p.returncode==0,p.stderr;return p.stdout
def cell(i,w):return dict(id=i,wave=w)
def group(name,cells):return dict(group_id=name,cells=cells)
def panel(ids,waves,records=[]):return dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records)
def targets(w):
 return [dict(wave=w,mode="repeat",measure="observed_count",op=">=",value="0"),dict(wave=w,mode="by_horizon",measure="eligible_ratio",op=">=",value="0")]
def bind(p,a,b,t=None,h=None):
 t=t or targets(p["selected_waves"][-1]);h=h or p["selected_waves"][-1];out={}
 for name,g in [("left",a),("right",b)]:
  c=dict(coupled_request=dict(panel=p,equality_groups=g),targets=t)
  cs=sha(invoke(P.parent/"cross-horizon-joint/cross_horizon.py",c));d=dict(joint_request=c,joint_stdout_sha256=cs,horizon_wave=h)
  out[name+"_request"]=d;out[name+"_stdout_sha256"]=sha(invoke(P.parent/"trajectory-topology/trajectory_topology.py",d))
 return out
def exhaustive(r):
 p=r["left_request"]["joint_request"]["coupled_request"]["panel"];ids=p["baseline_roster"];waves=p["selected_waves"];known={(x["id"],x["wave"]):"O" if x["observed"] else "M" if x["eligible"] else "I" for x in p["records"]};unknown=[(i,w) for i in ids for w in waves if (i,w) not in known]
 out={x:0 for x in ("both","left_only","right_only","neither")}
 for v in itertools.product("OMI",repeat=len(unknown)):
  state={**known,**dict(zip(unknown,v))}
  flags=[]
  for side in ("left","right"):
   g=r[side+"_request"]["joint_request"]["coupled_request"]["equality_groups"]
   flags.append(all(len({state[x["id"],x["wave"]]!="I" for x in a["cells"]})==1 for a in g))
  k="both" if all(flags) else "left_only" if flags[0] else "right_only" if flags[1] else "neither";out[k]+=1
 return out
class Test(unittest.TestCase):
 def check(self,r):
  q=call(P/"equality_model_overlap.py",r);self.assertEqual(q.returncode,0,q.stderr);x=json.loads(q.stdout);self.assertEqual({k:v["completions"] for k,v in x["completion_partition"].items()},exhaustive(r))
  for v in x["completion_partition"].values():self.assertEqual(v["completions"],v["joint_satisfying"]+v["all_defined_nonsatisfying"]+v["undefined"])
  return x
 def test_equal_counts_different_sets(self):
  p=panel(["PRIVATE_X"],["w1","w2","w3"]);a=[group("g",[cell("PRIVATE_X","w1"),cell("PRIVATE_X","w2")])];b=[group("h",[cell("PRIVATE_X","w2"),cell("PRIVATE_X","w3")])]
  r=bind(p,a,b);x=self.check(r);self.assertEqual(x["left_admissible"],15);self.assertEqual(x["right_admissible"],15);self.assertEqual(x["completion_partition"]["both"]["completions"],9);self.assertEqual(x["completion_partition"]["left_only"]["completions"],6);self.assertEqual(x["completion_partition"]["right_only"]["completions"],6);self.assertEqual(x["completion_partition"]["neither"]["completions"],6)
  self.assertNotIn("PRIVATE_X",json.dumps(x))
 def test_transitive_equivalent(self):
  p=panel(["x"],["a","b","c"]);a=[group("g",[cell("x","a"),cell("x","b")]),group("h",[cell("x","b"),cell("x","c")])];b=[group("j",[cell("x","a"),cell("x","b"),cell("x","c")])]
  x=self.check(bind(p,a,b));self.assertEqual(x["completion_partition"]["left_only"]["completions"],0);self.assertEqual(x["completion_partition"]["right_only"]["completions"],0)
 def test_empty_roster(self):
  x=self.check(bind(panel([],["t"]),[],[]));self.assertEqual(x["completion_partition"]["both"]["undefined"],1)
 def test_known_only(self):
  p=panel(["x"],["a"],[dict(id="x",wave="a",eligible=True,observed=True)]);self.check(bind(p,[],[]))
 def test_future_target_shorter_topology(self):
  p=panel(["x"],["a","b","c"]);self.check(bind(p,[],[group("j",[cell("x","a"),cell("x","c")])],h="a"))
 def test_receipt_and_model_binding(self):
  p=panel(["x"],["a","b"]);r=bind(p,[],[group("g",[cell("x","a"),cell("x","b")])])
  q=call(P/"equality_model_overlap.py",{**r,"left_stdout_sha256":"0"*64});self.assertEqual(q.returncode,2)
  r["right_request"]["horizon_wave"]="a";q=call(P/"equality_model_overlap.py",r);self.assertEqual(q.returncode,2)
 def test_joint_undefined_nonsatisfying_separate(self):
  p=panel(["x"],["a","b"]);t=[dict(wave="b",mode="repeat",measure="observed_count",op="==",value="1"),dict(wave="b",mode="by_horizon",measure="eligible_ratio",op=">=",value="0")]
  x=self.check(bind(p,[],[],t));self.assertEqual(x["completion_partition"]["both"]["undefined"],1);self.assertEqual(x["completion_partition"]["both"]["joint_satisfying"],3);self.assertEqual(x["completion_partition"]["both"]["all_defined_nonsatisfying"],5)
 def test_full_8_unknown_cap(self):
  p=panel(["x"],list("abcdefgh"));a=[group("l",[cell("x",w) for w in "abcd"])];b=[group("r",[cell("x",w) for w in "efgh"])]
  x=self.check(bind(p,a,b,h="b"));self.assertEqual(x["independent_completion_count"],6561)
 def test_tamper_refused_before_source_activation(self):
  r=bind(panel(["x"],["a"]),[],[])
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(P.parents[2]/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l12/equality-model-overlap/equality_model_overlap.py"
   target=root/"portable_lattice/l12/trajectory-topology/trajectory_topology.py";marker=root/"marker"
   target.write_bytes(target.read_bytes()+("\nfrom pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode())
   q=call(entry,r);self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH");self.assertFalse(marker.exists())
 def test_seeded_oracle(self):
  rng=random.Random(484)
  for _ in range(8):
   ids=["x","y"];waves=["a","b"];cells=[(i,w) for i in ids for w in waves];p=panel(ids,waves)
   a=[group("l",[cell(*v) for v in rng.sample(cells,2)])];b=[group("r",[cell(*v) for v in rng.sample(cells,2)])];self.check(bind(p,a,b))
if __name__=="__main__":unittest.main()
