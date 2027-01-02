import copy,hashlib,itertools,json,operator,subprocess,sys,tempfile,unittest,random,shutil
from collections import Counter
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;L=P.parent;CLI=P/"refinement_transport.py";K=L/"triple-common-support-gate/triple_gate.py";J=L/"three-wave-common-support/three_common.py";C=L/"cross-horizon-joint/cross_horizon.py"
def cj(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def run(p,q):return subprocess.run([sys.executable,"-I","-B",str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=120)
def get(p,q):
    z=run(p,q);assert z.returncode==0 and not z.stderr,(z.returncode,z.stderr);return z.stdout
def make(tr,groups=(),targets=None,indices=(0,1,2),floor=1,ranges=(("1","1"),("1","1")),minrate="1"):
    n=len(tr[0]) if tr else 3;waves=[f"w{i}" for i in range(n)];ids=[f"synthetic-private-{i}" for i in range(len(tr))]
    records=[dict(id=i,wave=w,eligible=t!="I",observed=t=="O") for i,v in zip(ids,tr) for w,t in zip(waves,v) if t!="U"]
    eq=[dict(group_id=f"g{j}",cells=[dict(id=ids[i],wave=waves[k]) for i,k in cells]) for j,cells in enumerate(groups)]
    q=dict(coupled_request=dict(panel=dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records),equality_groups=eq),targets=targets or [dict(wave=waves[i],mode="repeat",measure="eligible_count",op=">=",value="0") for i in range(3)])
    j=dict(joint_request=q,joint_stdout_sha256=sha(get(C,q)),target_indices=list(indices))
    return dict(three_wave_request=j,three_wave_stdout_sha256=sha(get(J,j)),min_common_denominator=floor,adjacent_difference_ranges=[dict(minimum=a,maximum=b) for a,b in ranges],min_all_three_observed_rate=minrate)
def bind(q):return dict(request=q,stdout_sha256=sha(get(K,q)))
E=L/"explicit-evidence-refinement/evidence_refinement.py"
T=P.parents[2]/"portable_lattice/l14/inert_table.py"
def chain(states,**kw):
 stages=[bind(make([s],**kw)) for s in states]
 return dict(stages=stages,refinement_stdout_sha256s=[sha(get(E,dict(before=a,after=b))) for a,b in zip(stages,stages[1:])])
def scenario(states):
 return chain(states,ranges=(("1","1"),("-1","1")),minrate="0")
def table(r,k):
 return json.loads(get(T,dict(operation="decode",**r[k])))["rows"]
class Test(unittest.TestCase):
 def good(self,q):
  z=run(CLI,q);self.assertEqual((z.returncode,z.stderr),(0,b""));self.assertNotIn(b'synthetic-private',z.stdout)
  return json.loads(z.stdout)
 def bad(self,q):
  z=run(CLI,q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"INVALID_REFINEMENT_TRANSPORT"}\n'))
 def test_order(self):
  a=self.good(scenario(["UUU","UUO","UMO"]));b=self.good(scenario(["UUU","UMU","UMO"]))
  self.assertEqual(a['request_sha256'],sha(cj(scenario(["UUU","UUO","UMO"]))))
  self.assertEqual(a['first_joint_loss_stage']['all_admissible'],2)
  self.assertEqual(b['first_joint_loss_stage']['all_admissible'],1)
  self.assertEqual(a['final_completion_count'],b['final_completion_count'])
  self.assertEqual(a['final_completion_count'],3)
 def test_direct_cartesian(self):
  states=["UUU","UUO","UMO"]; r=self.good(scenario(states))
  rows=table(r,'mask_transport');self.assertEqual(len(rows),68)
  for edge in range(2):
   for mask in list(range(16))+[None]:
    want=[]
    for s in states[edge:edge+2]:
     n=0
     for q in itertools.product("OMI",repeat=3):
      if not all(a=="U" or a==b for a,b in zip(s,q)):continue
      m=None if "I" in q else 1+2*int(int(q[1]=="O")-int(q[0]=="O")==1)+4+8
      n+=m==mask
     want.append(n)
    row=next(x for x in rows if x[:3]==[edge,"all_admissible",mask])
    self.assertEqual(row[3:6],want+[want[0]-want[1]])
 def test_zero_unknown(self):
  r=self.good(chain(["UUU","IUU","IOU"],ranges=(("-1","1"),("-1","1")),minrate="0"))
  rows=table(r,"mask_transport")
  self.assertEqual(next(x for x in rows if x[:3]==[1,"all_admissible",None])[3:6],[9,3,6])
 def test_stale(self):
  q=scenario(["UUU","UUO","UMO"])
  for f in [lambda z:z['refinement_stdout_sha256s'].__setitem__(0,'0'*64),lambda z:z['stages'][1].update(stdout_sha256='0'*64),lambda z:z.update(extra=0)]:
   x=copy.deepcopy(q);f(x);self.bad(x)
 def test_bounds(self):
  self.bad(dict(stages=[],refinement_stdout_sha256s=[]));self.bad(b'{"stages":[],"stages":[]}')
 def test_no_resurrection(self):
  q=scenario(["UUU","UUO","UMO"]);q['stages'][2]=bind(make(["UMM"],ranges=(("1","1"),("-1","1")),minrate="0"));self.bad(q)
 def test_empty_true(self):
  targets=[dict(wave=f"w{i}",mode="repeat",measure="eligible_count",op=">=",value="0") for i in range(3)]+[dict(wave="w3",mode="repeat",measure="eligible_ratio",op="==",value="1")]
  q=chain(["UUUU","UUUI","OUUI"],targets=targets,ranges=(("-1","1"),("-1","1")),minrate="0")
  r=self.good(q);rows=table(r,"summary_transport")
  self.assertEqual(next(x for x in rows if x[:3]==[0,"original_conjunction_true","retained"])[3],0)
  self.assertEqual(next(x for x in rows if x[:3]==[1,"original_conjunction_true","before"])[-1],"empty_domain")
 def test_five_stages(self):
  r=self.good(chain(["UUUU","OUUU","OOUU","OOOU","OOOO"],ranges=(("-1","1"),("-1","1")),minrate="0"))
  self.assertEqual((r["stage_count"],r["final_completion_count"],len(table(r,"mask_transport"))),(5,1,136))
 def test_exact_source_refusal(self):
  q=scenario(["UUU","UUO","UMO"])
  with tempfile.TemporaryDirectory() as name:
   root=Path(name);entry=root/CLI.relative_to(P.parents[2]);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry)
   marker=root/"marker"
   for d in json.loads((P/"SOURCE_PINS.json").read_text()):
    f=root/d["path"];f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(P.parents[2]/d["path"],f)
   for d in json.loads((P/"SOURCE_PINS.json").read_text()):
    f=root/d["path"];b=f.read_bytes();code=("open("+repr(str(marker))+").close()\n").encode();f.write_bytes(code+b" "*(len(b)-len(code)))
    z=run(entry,q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b"",b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());f.write_bytes(b)
if __name__=="__main__":unittest.main()
