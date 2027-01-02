import json,hashlib,random,subprocess,sys,unittest,tempfile,shutil,copy
from pathlib import Path
P=Path(__file__).resolve().parent
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def call(path,q):return subprocess.run([sys.executable,"-I","-B",str(path)],input=json.dumps(q).encode(),capture_output=True)
def invoke(path,q):
 p=call(path,q);assert p.returncode==0,p.stderr;return json.loads(p.stdout)
def snap(rows,threshold=1):return dict(required_columns=["a"],candidates=[dict(column="b",cost=1)],strata=[dict(stratum_id="x",minimum_complete=threshold,rows=rows)])
def pair(i,j,g="x"):return dict(stratum_id=g,before_index=i,after_index=j)
def bind(b,a,pairs,cols=["b"],threshold=1):
 r=dict(before=b,after=a);b_actual=invoke(P.parent/"frontier-stability/frontier_stability.py",r)
 return dict(stability_request=r,stability_receipt_sha256=digest(b_actual),selected_optional_columns=cols,row_correspondences=pairs,paired_thresholds=[dict(stratum_id=g["stratum_id"],minimum_both_complete=threshold) for g in b["strata"]])
def state(row,k):return "absent" if k not in row else "null" if row[k] is None else "observed"
class Test(unittest.TestCase):
 def check(self,r):
  p=call(P/"paired_support.py",r);self.assertEqual(p.returncode,0,p.stderr);x=json.loads(p.stdout);q=r["stability_request"];fields=q["before"]["required_columns"]+r["selected_optional_columns"]
  B={g["stratum_id"]:g["rows"] for g in q["before"]["strata"]};A={g["stratum_id"]:g["rows"] for g in q["after"]["strata"]}
  for g in x["strata"]:
   name=g["stratum_id"];b,a=B[name],A[name];pairs=[(z["before_index"],z["after_index"]) for z in r["row_correspondences"] if z["stratum_id"]==name]
   bc=[all(k in row and row[k] is not None for k in fields) for row in b];ac=[all(k in row and row[k] is not None for k in fields) for row in a]
   expected={"both":sum(bc[i] and ac[j] for i,j in pairs),"before_only":sum(bc[i] and not ac[j] for i,j in pairs),"after_only":sum(not bc[i] and ac[j] for i,j in pairs),"neither":sum(not bc[i] and not ac[j] for i,j in pairs)}
   self.assertEqual(g["paired_completeness"],expected)
   self.assertEqual(g["before_complete_support"],sum(bc));self.assertEqual(g["after_complete_support"],sum(ac))
   self.assertEqual(g["unpaired_before"]["complete"],sum(v for i,v in enumerate(bc) if i not in {z[0] for z in pairs}));self.assertEqual(g["unpaired_after"]["complete"],sum(v for j,v in enumerate(ac) if j not in {z[1] for z in pairs}))
   for f in g["field_transitions"]:
    k=f["column"];states=["absent","null","observed"];matrix=[[sum(state(b[i],k)==u and state(a[j],k)==v for i,j in pairs) for v in states] for u in states];self.assertEqual(f["matrix"],matrix)
  return x
 def test_same_receipt_different_overlap(self):
  s=snap([dict(a=1,b=2),dict(a=1,b=None)]);a=self.check(bind(s,s,[pair(0,0),pair(1,1)]));b=self.check(bind(s,s,[pair(0,1),pair(1,0)]))
  self.assertEqual(a["stability_receipt_sha256"],b["stability_receipt_sha256"]);self.assertEqual(a["strata"][0]["paired_completeness"]["both"],1);self.assertEqual(b["strata"][0]["paired_completeness"]["both"],0)
 def test_partial_and_unpaired(self):
  x=self.check(bind(snap([dict(a=1,b=1),dict(a=1,b=1)]),snap([dict(a=1),dict(a=1,b=1),dict(a=1,b=1)]),[pair(0,0)]))
  self.assertEqual(x["strata"][0]["support_delta"],0);self.assertEqual(x["strata"][0]["delta_decomposition"]["paired_gain_minus_loss"],-1);self.assertEqual(x["strata"][0]["delta_decomposition"]["unpaired_after_minus_before"],1)
 def test_zero_and_withheld(self):
  x=self.check(bind(snap([],0),snap([],0),[],threshold=None));self.assertIsNone(x["strata"][0]["paired_both_rate"]);self.assertIsNone(x["strata"][0]["paired_threshold_met"])
 def test_explicit_zero_threshold(self):
  x=self.check(bind(snap([],0),snap([],0),[],threshold=0));self.assertTrue(x["strata"][0]["paired_threshold_met"])
 def test_typed_nonnull_states(self):
  b=snap([dict(a=False,b=0),dict(a="",b=None),dict(a=0)]);a=snap([dict(a=0,b=None),dict(a=False),dict(a="",b=0)])
  self.check(bind(b,a,[pair(i,i) for i in range(3)]))
 def test_named_strata(self):
  b=snap([dict(a=1,b=1)]);b["strata"].append(dict(stratum_id="y",minimum_complete=1,rows=[dict(a=1,b=1)]))
  a=copy.deepcopy(b);a["strata"][1]["rows"][0].pop("b");self.check(bind(b,a,[pair(0,0),pair(0,0,"y")]))
 def test_refusal(self):
  s=snap([dict(a=1,b=1),dict(a=1)]);r=bind(s,s,[pair(0,0)])
  for key,val in [("stability_receipt_sha256","0"*64),("row_correspondences",[pair(0,0),pair(0,1)]),("row_correspondences",[pair(0,0),pair(1,0)]),("row_correspondences",[pair(4,0)]),("row_correspondences",[pair(0,0,"z")]),("selected_optional_columns",["z"]),("paired_thresholds",[])]:
   p=call(P/"paired_support.py",{**r,key:val});self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
 def test_full_pair_cap_and_no_values_or_ordinals(self):
  s=snap([dict(a="SECRET_SYNTH",b=1) for _ in range(256)])
  r=bind(s,s,[pair(i,255-i) for i in range(256)]);q=call(P/"paired_support.py",r);self.assertEqual(q.returncode,0,q.stderr);x=json.loads(q.stdout);self.assertEqual(x["paired_total"],256);self.assertNotIn(b"SECRET_SYNTH",q.stdout);self.assertNotIn(b"before_index",q.stdout);self.assertNotIn(b"after_index",q.stdout)
  r["row_correspondences"].append(pair(0,0));q=call(P/"paired_support.py",r);self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"PAIR_GATE")
 def test_tamper_refused_before_source_activation(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(P.parents[2]/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l06/paired-complete-case-support/paired_support.py";target=root/"portable_lattice/l06/frontier-stability/frontier_stability.py";marker=root/"marker"
   target.write_bytes(target.read_bytes()+("\nfrom pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode())
   q=call(entry,{});self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH");self.assertFalse(marker.exists())
 def test_seeded_oracle(self):
  rng=random.Random(366)
  for _ in range(20):
   def rows():return [{k:rng.choice([None,False,0,1,""]) for k in ["a","b"] if rng.randrange(3)} for i in range(rng.randrange(5))]
   b,a=rows(),rows();n=rng.randrange(min(len(b),len(a))+1);pairs=list(zip(rng.sample(range(len(b)),n),rng.sample(range(len(a)),n)))
   self.check(bind(snap(b),snap(a),[pair(i,j) for i,j in pairs],threshold=rng.randrange(3)))
if __name__=="__main__":unittest.main()
