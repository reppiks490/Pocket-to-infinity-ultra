import hashlib,itertools,json,random,subprocess,sys,unittest,tempfile,shutil
from pathlib import Path
P=Path(__file__).resolve().parent
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q):return subprocess.run([sys.executable,"-I","-B",str(path)],input=canon(q),capture_output=True,timeout=180)
def invoke(path,q):
 p=call(path,q);assert p.returncode==0,p.stderr;return p.stdout
def panel(ids,waves,rows=None):
 records=[]
 if rows is not None:
  for i,r in zip(ids,rows):
   for w,s in zip(waves,r):
    if s!="U":records.append(dict(id=i,wave=w,eligible=s!="I",observed=s=="O"))
 return dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records)
def motif(w,p):return dict(start_wave=w,pattern=p)
def bind(p,l,r,groups=[],targets=None,h=None):
 w=p["selected_waves"][-1];targets=targets or [dict(wave=w,mode="repeat",measure="observed_count",op=">=",value="0"),dict(wave=w,mode="by_horizon",measure="eligible_ratio",op=">=",value="0")]
 c=dict(coupled_request=dict(panel=p,equality_groups=groups),targets=targets);cs=sha(invoke(P.parent/"cross-horizon-joint/cross_horizon.py",c));d=dict(joint_request=c,joint_stdout_sha256=cs,horizon_wave=h or w)
 return dict(topology_request=d,topology_stdout_sha256=sha(invoke(P.parent/"trajectory-topology/trajectory_topology.py",d)),left_motif=l,right_motif=r)
def oracle(q):
 r=q["topology_request"]["joint_request"]["coupled_request"];p=r["panel"];ids=p["baseline_roster"];waves=p["selected_waves"];known={(x["id"],x["wave"]):"O" if x["observed"] else "M" if x["eligible"] else "I" for x in p["records"]};unknown=[(i,w) for i in ids for w in waves if (i,w) not in known];out={}
 for v in itertools.product("OMI",repeat=len(unknown)):
  state={**known,**dict(zip(unknown,v))}
  valid=all(len({state[c["id"],c["wave"]]!="I" for c in g["cells"]})==1 for g in r["equality_groups"])
  hit=[]
  for name in ("left_motif","right_motif"):
   m=q[name];start=waves.index(m["start_wave"]);hit.append({i for i in ids if all(state[i,waves[start+j]]==s for j,s in enumerate(m["pattern"]))})
  l,rr=hit;k=(len(l),len(rr),len(l&rr));u=out.setdefault(k,[0,0]);u[0]+=1;u[1]+=valid
 return out
class Test(unittest.TestCase):
 def check(self,r):
  p=call(P/"paired_motifs.py",r);self.assertEqual(p.returncode,0,p.stderr);x=json.loads(p.stdout)
  actual={(v["left_count"],v["right_count"],v["both_count"]):[v["independent_completions"],v["admissible_completions"]] for v in x["distribution"]}
  self.assertEqual(actual,oracle(r))
  for y in x["distribution"]:
   self.assertEqual(y["either_count"],y["left_count"]+y["right_count"]-y["both_count"]);self.assertEqual(y["neither_count"],x["roster_count"]-y["either_count"])
   self.assertEqual(y["admissible_completions"],y["joint_satisfying"]+y["all_defined_nonsatisfying"]+y["undefined"])
  return x
 def test_same_topology_different_joint_motif(self):
  ids=["PRIVATE_A","PRIVATE_B"];waves=["w1","w2","w3","w4"];t=[dict(wave="w4",mode="repeat",measure="observed_count",op="==",value="1"),dict(wave="w4",mode="continuous",measure="observed_count",op="==",value="0")]
  l,r=motif("w1","OM"),motif("w3","MO")
  a=bind(panel(ids,waves,["OOMO","OMMI"]),l,r,targets=t);b=bind(panel(ids,waves,["OMMO","MOOI"]),l,r,targets=t)
  da=json.loads(invoke(P.parent/"trajectory-topology/trajectory_topology.py",a["topology_request"]));db=json.loads(invoke(P.parent/"trajectory-topology/trajectory_topology.py",b["topology_request"]));self.assertEqual(da["topology_distribution"],db["topology_distribution"])
  x,y=self.check(a),self.check(b);self.assertEqual(x["distribution"][0]["both_count"],0);self.assertEqual(y["distribution"][0]["both_count"],1);self.assertNotIn("PRIVATE_",json.dumps(y))
 def test_empty_and_undefined(self):
  x=self.check(bind(panel([],["a","b"]),motif("a","OM"),motif("a","MO")));self.assertEqual(x["distribution"][0]["undefined"],1)
 def test_overlapping_windows(self):
  self.check(bind(panel(["x"],["a","b","c"],["OMO"]),motif("a","OM"),motif("b","MO")))
 def test_equality_and_known(self):
  groups=[dict(group_id="g",cells=[dict(id="x",wave="a"),dict(id="x",wave="c")])]
  self.check(bind(panel(["x"],["a","b","c"],["UMU"]),motif("a","OM"),motif("b","MI"),groups))
 def test_refusals(self):
  r=bind(panel(["x"],["a","b","c"]),motif("a","OM"),motif("b","MO"))
  for k,v in [("topology_stdout_sha256","0"*64),("left_motif",motif("a","UO")),("left_motif",motif("c","OO")),("left_motif",r["right_motif"])]:
   q=call(P/"paired_motifs.py",{**r,k:v});self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
 def test_full_8_unknown_bound(self):
  p=panel(["x"],list("abcdefgh"));r=bind(p,motif("a","OM"),motif("g","MO"));x=self.check(r);self.assertEqual(x["independent_completion_count"],6561)
 def test_no_joint_satisfying_bounds_withheld(self):
  t=[dict(wave="b",mode="repeat",measure="observed_count",op="==",value="1"),dict(wave="b",mode="by_horizon",measure="eligible_count",op=">=",value="0")]
  x=self.check(bind(panel(["x"],["a","b"],["MM"]),motif("a","OM"),motif("a","MM"),targets=t));self.assertIsNone(x["joint_satisfying_bounds"]);self.assertEqual(x["all_defined_nonsatisfying_completion_count"],1)
 def test_tamper_refused_before_activation(self):
  r=bind(panel(["x"],["a","b"]),motif("a","OM"),motif("a","MO"))
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(P.parents[2]/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l12/paired-trajectory-motifs/paired_motifs.py";target=root/"portable_lattice/l12/trajectory-topology/trajectory_topology.py";marker=root/"marker"
   target.write_bytes(target.read_bytes()+("\nfrom pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode())
   q=call(entry,r);self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH");self.assertFalse(marker.exists())
 def test_seeded_oracle(self):
  rng=random.Random(82)
  for _ in range(8):
   rows=["".join(rng.choice("OMIU") for k in range(3)) for i in range(2)]
   self.check(bind(panel(["x","y"],["a","b","c"],rows),motif("a",rng.choice(["OM","MO","II"])),motif("b",rng.choice(["OM","MO","II"]))))
if __name__=="__main__":unittest.main()
