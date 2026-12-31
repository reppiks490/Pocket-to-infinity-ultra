import copy,json,hashlib,random,subprocess,sys,unittest,tempfile,shutil,py_compile,os
from pathlib import Path
P=Path(__file__).resolve().parent
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def cell(i,k,g="x"):return dict(stratum_id=g,row_index=i,column=k)
def request(rows,cells,threshold=1,cols=["c"]):
 s=dict(required_columns=["a","b"],candidates=[dict(column="c",cost=1)],strata=[dict(stratum_id="x",minimum_complete=threshold,rows=rows)])
 return bind(s,cells,cols)
def bind(s,cells,cols):
 r=dict(snapshot=s,snapshot_sha256=digest(s),uncertain_cells=[])
 q=subprocess.run([sys.executable,"-I","-B",str(P.parent/"availability-robustness/availability_robustness.py")],input=json.dumps(r).encode(),capture_output=True);assert q.returncode==0,q.stderr
 return dict(availability_request=r,availability_receipt_sha256=digest(json.loads(q.stdout)),nominated_observed_cells=cells,selected_optional_columns=cols)
def call(r,entry=None):return subprocess.run([sys.executable,"-I","-B",str(entry or P/"observed_support_fragility.py")],input=json.dumps(r).encode(),capture_output=True)
def oracle(r):
 s=r["availability_request"]["snapshot"];cols=s["required_columns"]+r["selected_optional_columns"];groups=sorted(s["strata"],key=lambda g:g["stratum_id"]);cells=sorted(r["nominated_observed_cells"],key=lambda c:(c["stratum_id"],c["row_index"],c["column"]))
 masks=list(range(1<<len(cells)));vectors=[]
 for m in masks:
  gone={(c["stratum_id"],c["row_index"],c["column"]) for j,c in enumerate(cells) if m>>j&1}
  vectors.append([sum(all(row.get(k) is not None and (g["stratum_id"],i,k) not in gone for k in cols) for i,row in enumerate(g["rows"])) for g in groups])
 def extrema(flags):
  return ([m for m in masks if not flags[m] and not any(n!=m and n&m==n and not flags[n] for n in masks)],[m for m in masks if flags[m] and not any(n!=m and n&m==m and flags[n] for n in masks)])
 return vectors,[extrema([v[j]>=g["minimum_complete"] for v in vectors]) for j,g in enumerate(groups)],extrema([all(v[j]>=g["minimum_complete"] for j,g in enumerate(groups)) for v in vectors])
class Test(unittest.TestCase):
 def check(self,r):
  q=call(r);self.assertEqual(q.returncode,0,q.stderr);x=json.loads(q.stdout);v,local,glob=oracle(r)
  self.assertEqual(x["support_vectors"],v)
  for region,(lo,hi) in zip([x["global"]]+x["strata"],[glob]+local):
   self.assertEqual([a["mask"] for a in region["minimal_insufficient"]],lo);self.assertEqual([a["mask"] for a in region["maximal_sufficient"]],hi)
   for a in region["minimal_insufficient"]:
    self.assertTrue(a["obstructions"])
    for ob in a["obstructions"]:
     self.assertEqual(ob["baseline_support"]-ob["support"],len(ob["newly_lost_rows"]))
     self.assertEqual(ob["shortfall"],ob["threshold"]-ob["support"])
  return x
 def test_equal_baseline_distinct_cuts(self):
  rows=[dict(a=1,b=2,c=3),dict(a=4,b=5,c=6)]
  a=self.check(request(rows,[cell(0,"a"),cell(0,"b")]))
  b=self.check(request(rows,[cell(0,"a"),cell(1,"a")]))
  self.assertEqual(a["baseline_support"],b["baseline_support"]);self.assertEqual(a["global"]["minimal_insufficient"],[]);self.assertEqual([v["mask"] for v in b["global"]["minimal_insufficient"]],[3])
 def test_equal_extrema_distinct_cuts(self):
  rows=[dict(a=1,b=2,c=3),dict(a=4,b=5,c=6)]
  a=self.check(request(rows,[cell(i,k) for i in range(2) for k in ["a","b"]]))
  b=self.check(request(rows,[cell(0,k) for k in ["a","b","c"]]+[cell(1,"a")]))
  self.assertEqual(a["support_lower"],b["support_lower"]);self.assertEqual(a["support_upper"],b["support_upper"])
  self.assertEqual([v["mask"] for v in a["global"]["minimal_insufficient"]],[5,6,9,10]);self.assertEqual([v["mask"] for v in b["global"]["minimal_insufficient"]],[9,10,12])
 def test_baseline_insufficient(self):
  x=self.check(request([dict(a=1,b=None,c=1)],[cell(0,"a")]))
  self.assertEqual(x["global"]["status"],"baseline_insufficient");self.assertFalse(x["global"]["minimal_insufficient"][0]["loss_caused"])
 def test_nonselected_nomination(self):
  x=self.check(request([dict(a=False,b=0,c="")],[cell(0,"c")],cols=[]));self.assertEqual(x["global"]["status"],"unbreakable_with_nominations")
 def test_existing_incomplete_not_double_counted(self):
  x=self.check(request([dict(a=1,b=None,c=1),dict(a=2,b=3,c=4)],[cell(0,"a"),cell(1,"a")]))
  self.assertEqual(x["global"]["minimal_insufficient"][0]["obstructions"][0]["newly_lost_rows"][0]["row_index"],1)
 def test_empty_and_zero(self):self.check(request([],[],0))
 def test_empty_nomination(self):self.check(request([dict(a=1,b=1,c=1)],[]))
 def test_no_relevant_fields(self):
  s=dict(required_columns=[],candidates=[dict(column="c",cost=0)],strata=[dict(stratum_id="x",minimum_complete=1,rows=[dict(c=1)])]);self.check(bind(s,[cell(0,"c")],[]))
 def test_named_strata(self):
  s=dict(required_columns=["a"],candidates=[dict(column="c",cost=0)],strata=[dict(stratum_id="x",minimum_complete=1,rows=[dict(a=1,c=1)]),dict(stratum_id="y",minimum_complete=1,rows=[dict(a=1,c=1)])]);self.check(bind(s,[cell(0,"a","x"),cell(0,"a","y")],["c"]))
 def test_refusals(self):
  r=request([dict(a=1,b=None,c=1)],[cell(0,"a")])
  for key,value in [("availability_receipt_sha256","0"*64),("nominated_observed_cells",[cell(0,"b")]),("nominated_observed_cells",[cell(0,"z")]),("nominated_observed_cells",[cell(0,"a"),cell(0,"a")]),("selected_optional_columns",["z"]),("selected_optional_columns",["c","c"])]:
   z=copy.deepcopy(r);z[key]=value;q=call(z);self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
 def test_cap_and_no_raw_values(self):
  rows=[dict(a="secret-value-123",b="secret-value-123",c="secret-value-123") for _ in range(3)]
  cells=[cell(i,k) for i in range(3) for k in ["a","b","c"]]
  r=request(rows,cells[:7]);q=call(r);self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"NOMINATION_GATE")
  r=request(rows,cells[:6]);q=call(r);self.assertEqual(q.returncode,0,q.stderr);self.assertNotIn(b"secret-value-123",q.stdout);self.assertEqual(json.loads(q.stdout)["completion_count"],64)
 def test_tamper_refused_before_source_activation(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(P.parents[2]/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l06/observed-support-fragility/observed_support_fragility.py"
   target=root/"portable_lattice/l06/availability-robustness/availability_robustness.py";marker=root/"marker"
   target.write_bytes(target.read_bytes()+("\nfrom pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode())
   q=call({},entry=entry);self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH");self.assertFalse(marker.exists())
 def test_timestamp_valid_cache_ignored(self):
  r=request([dict(a=1,b=2,c=3)],[cell(0,"a")])
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(P.parents[2]/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l06/observed-support-fragility/observed_support_fragility.py"
   target=root/"portable_lattice/l06/availability-robustness/availability_robustness.py"
   marker=root/"marker";orig=target.read_bytes();st=target.stat()
   code=("from pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode()
   target.write_bytes(code+b" "*(len(orig)-len(code)));os.utime(target,ns=(st.st_atime_ns,st.st_mtime_ns));py_compile.compile(str(target),doraise=True)
   target.write_bytes(orig);os.utime(target,ns=(st.st_atime_ns,st.st_mtime_ns))
   q=call(r,entry=entry);self.assertEqual(q.returncode,0,q.stderr);self.assertFalse(marker.exists())
 def test_seeded_oracle(self):
  rng=random.Random(932)
  for _ in range(28):
   rows=[{k:rng.choice([None,0,False,1]) for k in ["a","b","c"] if rng.randrange(3)} for i in range(3)]
   possible=[cell(i,k) for i,row in enumerate(rows) for k in ["a","b","c"] if row.get(k) is not None];rng.shuffle(possible)
   self.check(request(rows,possible[:rng.randrange(min(5,len(possible))+1)],rng.randrange(4)))
if __name__=="__main__":unittest.main()
