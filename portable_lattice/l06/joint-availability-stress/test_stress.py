import copy,json,hashlib,random,subprocess,sys,unittest,tempfile,shutil
from pathlib import Path
P=Path(__file__).resolve().parent
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def call(path,q):return subprocess.run([sys.executable,"-I","-B",str(path)],input=json.dumps(q).encode(),capture_output=True)
def invoke(path,q):
 r=call(path,q);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
def gain(i,k,g="x",state="absent"):return dict(stratum_id=g,row_index=i,column=k,baseline_state=state,allowed_states=["unavailable","available"])
def loss(i,k,g="x"):return dict(stratum_id=g,row_index=i,column=k)
def bind(s,g,l,cols=["c"]):
 base=dict(snapshot=s,snapshot_sha256=digest(s),uncertain_cells=[])
 c=P.parent/"availability-robustness/availability_robustness.py"
 gq={**base,"uncertain_cells":g}
 dq=dict(availability_request=gq,availability_receipt_sha256=digest(invoke(c,gq)),selected_optional_columns=cols)
 eq=dict(availability_request=base,availability_receipt_sha256=digest(invoke(c,base)),selected_optional_columns=cols,nominated_observed_cells=l)
 d=invoke(P.parent/"availability-certificates/availability_certificates.py",dq);e=invoke(P.parent/"observed-support-fragility/observed_support_fragility.py",eq)
 return dict(gain_request=dq,loss_request=eq,gain_receipt_sha256=digest(d),loss_receipt_sha256=digest(e))
def spec(rows,threshold=1):return dict(required_columns=["a","b"],candidates=[dict(column="c",cost=1)],strata=[dict(stratum_id="x",minimum_complete=threshold,rows=rows)])
def oracle(r):
 s=r["gain_request"]["availability_request"]["snapshot"];fields=s["required_columns"]+r["gain_request"]["selected_optional_columns"];groups=sorted(s["strata"],key=lambda g:g["stratum_id"])
 g=sorted(r["gain_request"]["availability_request"]["uncertain_cells"],key=lambda c:(c["stratum_id"],c["row_index"],c["column"]));l=sorted(r["loss_request"]["nominated_observed_cells"],key=lambda c:(c["stratum_id"],c["row_index"],c["column"]))
 out=[]
 for gm in range(1<<len(g)):
  for lm in range(1<<len(l)):
   gained={(x["stratum_id"],x["row_index"],x["column"]) for j,x in enumerate(g) if gm>>j&1}
   lost={(x["stratum_id"],x["row_index"],x["column"]) for j,x in enumerate(l) if lm>>j&1}
   counts=[]
   for st in groups:
    n=0
    for i,row in enumerate(st["rows"]):
     # independent set union/difference (rather than bit formula)
     before={k for k,v in row.items() if v is not None};added={k for k in fields if (st["stratum_id"],i,k) in gained};removed={k for k in fields if (st["stratum_id"],i,k) in lost}
     n+=set(fields)<=(before|added)-removed
    counts.append(n)
   out.append((gm,lm,counts))
 return out
class Test(unittest.TestCase):
 def check(self,r):
  p=call(P/"joint_availability_stress.py",r);self.assertEqual(p.returncode,0,p.stderr);x=json.loads(p.stdout);o=oracle(r)
  self.assertEqual([(a["gain_mask"],a["loss_mask"],a["support"]) for a in x["scenarios"]],o)
  by={(g,l):v for g,l,v in o};base=by[0,0]
  for a in x["scenarios"]:
   gm,lm=a["gain_mask"],a["loss_mask"];self.assertEqual(a["interaction"],[z-u-v+b for z,u,v,b in zip(a["support"],by[gm,0],by[0,lm],base)])
  groups=sorted(r["gain_request"]["availability_request"]["snapshot"]["strata"],key=lambda g:g["stratum_id"]);self.assertEqual(x["global_summary"]["feasible_count"],sum(all(n>=g["minimum_complete"] for n,g in zip(v,groups)) for _,_,v in o))
  return x
 def test_equal_axes_distinct_joint(self):
  s=spec([dict(a=1,c=1),dict(a=1,b=1,c=1),dict(a=1)])
  a=self.check(bind(s,[gain(0,"b")],[loss(0,"a")]));b=self.check(bind(s,[gain(0,"b")],[loss(2,"a")]))
  self.assertEqual(a["gain_axis_support"],b["gain_axis_support"]);self.assertEqual(a["loss_axis_support"],b["loss_axis_support"])
  self.assertEqual(a["scenarios"][-1]["interaction"],[-1]);self.assertEqual(b["scenarios"][-1]["interaction"],[0])
  self.assertEqual(a["scenarios"][-1]["support"],[1]);self.assertEqual(b["scenarios"][-1]["support"],[2])
 def test_gain_only(self):self.check(bind(spec([dict(a=1,c=1)]),[gain(0,"b")],[]))
 def test_loss_only(self):self.check(bind(spec([dict(a=1,b=1,c=1)]),[],[loss(0,"a")]))
 def test_empty(self):self.check(bind(spec([],0),[],[]))
 def test_null_and_zero(self):self.check(bind(spec([dict(a=False,b=None,c=0)]),[gain(0,"b",state="null")],[loss(0,"c")]))
 def test_irrelevant(self):self.check(bind(spec([dict(a=1,b=1)]),[gain(0,"c")],[loss(0,"a")],[]))
 def test_named_strata(self):
  s=spec([dict(a=1,c=1)]);s["strata"].append(dict(stratum_id="y",minimum_complete=1,rows=[dict(a=1,b=1,c=1)]));self.check(bind(s,[gain(0,"b")],[loss(0,"a","y")]))
 def test_refusals(self):
  r=bind(spec([dict(a=1,c=1)]),[gain(0,"b")],[loss(0,"a")])
  for k,v in [("gain_receipt_sha256","0"*64),("loss_receipt_sha256","0"*64)]:
   p=call(P/"joint_availability_stress.py",{**r,k:v});self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
  r["loss_request"]["selected_optional_columns"]=[];self.assertEqual(call(P/"joint_availability_stress.py",r).returncode,2)
 def test_cap_and_aggregate_only(self):
  rows=[dict(a=1,c="SECRET_SYNTH"),dict(a=1,c="SECRET_SYNTH"),dict(a=1,c="SECRET_SYNTH")]
  r=bind(spec(rows),[gain(i,"b") for i in range(3)],[loss(i,"a") for i in range(3)])
  q=call(P/"joint_availability_stress.py",r);self.assertEqual(q.returncode,0,q.stderr);x=json.loads(q.stdout);self.assertEqual(x["completion_count"],64);self.assertNotIn(b"SECRET_SYNTH",q.stdout);self.assertNotIn(b"row_index",q.stdout)
  r["loss_request"]["nominated_observed_cells"].append(loss(0,"c"));q=call(P/"joint_availability_stress.py",r);self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"JOINT_CAP")
 def test_tamper_refused_before_source_activation(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);shutil.copytree(P.parents[2]/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l06/joint-availability-stress/joint_availability_stress.py";target=root/"portable_lattice/l06/availability-certificates/availability_certificates.py";marker=root/"marker"
   target.write_bytes(target.read_bytes()+("\nfrom pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode())
   q=call(entry,{});self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH");self.assertFalse(marker.exists())
 def test_seeded_oracle(self):
  rng=random.Random(873)
  for _ in range(14):
   rows=[{k:rng.choice([None,False,1]) for k in ["a","b","c"] if rng.randrange(3)} for i in range(2)]
   gains=[gain(i,k,state="null" if k in row else "absent") for i,row in enumerate(rows) for k in ("a","b","c") if row.get(k) is None]
   losses=[loss(i,k) for i,row in enumerate(rows) for k in ("a","b","c") if row.get(k) is not None]
   rng.shuffle(gains);rng.shuffle(losses);self.check(bind(spec(rows,rng.randrange(3)),gains[:rng.randrange(min(3,len(gains))+1)],losses[:rng.randrange(min(3,len(losses))+1)]))
if __name__=="__main__":unittest.main()
