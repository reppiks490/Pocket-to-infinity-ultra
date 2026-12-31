import copy,json,hashlib,random,subprocess,sys,unittest,tempfile,shutil,py_compile,os
from pathlib import Path
P=Path(__file__).resolve().parent
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def cell(i,k,group="x",state="absent"):return dict(stratum_id=group,row_index=i,column=k,baseline_state=state,allowed_states=["unavailable","available"])
def request(rows,cells,threshold=1):
 s=dict(required_columns=["a","b"],candidates=[dict(column="c",cost=1)],strata=[dict(stratum_id="x",minimum_complete=threshold,rows=rows)])
 return dict(snapshot=s,snapshot_sha256=digest(s),uncertain_cells=cells)
def bind(r,cols=["c"]):
 q=subprocess.run([sys.executable,"-I","-B",str(P.parent/"availability-robustness/availability_robustness.py")],input=json.dumps(r).encode(),capture_output=True)
 assert q.returncode==0,q.stderr
 return dict(availability_request=r,availability_receipt_sha256=digest(json.loads(q.stdout)),selected_optional_columns=cols)
def call(r):
 return subprocess.run([sys.executable,"-I","-B",str(P/"availability_certificates.py")],input=json.dumps(r).encode(),capture_output=True)
def oracle(r,cols):
 groups=sorted(r["snapshot"]["strata"],key=lambda g:g["stratum_id"]);cells=sorted(r["uncertain_cells"],key=lambda x:(x["stratum_id"],x["row_index"],x["column"]))
 masks=list(range(1<<len(cells)));vectors=[]
 for m in masks:
  active={(c["stratum_id"],c["row_index"],c["column"]) for j,c in enumerate(cells) if m>>j&1}
  vectors.append([sum(all(row.get(k) is not None or (g["stratum_id"],i,k) in active for k in r["snapshot"]["required_columns"]+cols) for i,row in enumerate(g["rows"])) for g in groups])
 def extrema(feasible):
  return ([m for m in masks if feasible[m] and not any(n!=m and n&m==n and feasible[n] for n in masks)],[m for m in masks if not feasible[m] and not any(n!=m and n&m==m and not feasible[n] for n in masks)])
 return vectors,[extrema([v[j]>=g["minimum_complete"] for v in vectors]) for j,g in enumerate(groups)],extrema([all(v[j]>=g["minimum_complete"] for j,g in enumerate(groups)) for v in vectors])
class Test(unittest.TestCase):
 def check(self,r,cols=["c"]):
  p=call(bind(r,cols));self.assertEqual(p.returncode,0,p.stderr);o=json.loads(p.stdout);v,local,glob=oracle(r,cols)
  self.assertEqual(o["support_vectors"],v)
  for region,(lo,hi) in zip([o["global"]]+o["strata"],[glob]+local):
   self.assertEqual([x["mask"] for x in region["minimal_sufficient"]],lo)
   self.assertEqual([x["mask"] for x in region["maximal_insufficient"]],hi)
   for x in region["minimal_sufficient"]:
    self.assertEqual(x["neighbor_masks"],[x["mask"]^(1<<j) for j in range(len(r["uncertain_cells"])) if x["mask"]>>j&1])
   for x in region["maximal_insufficient"]:
    self.assertTrue(x["obstructions"])
    for obs in x["obstructions"]:
     self.assertGreater(obs["shortfall"],0)
  return o
 def test_equal_extrema_distinct_certificates(self):
  a=request([{"c":1},{"c":1}],[cell(i,k) for i in range(2) for k in ["a","b"]])
  b=request([{"b":1,"c":1},{"b":1,"c":1},{"c":1},{"c":1}],[cell(i,"a") for i in range(4)])
  x,y=self.check(a),self.check(b)
  self.assertEqual(x["support_lower"],y["support_lower"]);self.assertEqual(x["support_upper"],y["support_upper"])
  self.assertEqual([z["mask"] for z in x["global"]["minimal_sufficient"]],[3,12])
  self.assertEqual([z["mask"] for z in y["global"]["minimal_sufficient"]],[1,2])
 def test_null_and_absent(self):
  x=self.check(request([{"a":None,"c":1}],[cell(0,"a",state="null")]))
  self.assertEqual(x["global"]["maximal_insufficient"][0]["mask"],1)
  self.assertEqual(x["global"]["maximal_insufficient"][0]["obstructions"][0]["incomplete_rows"][0]["missing_fields"][0]["reason"],"fixed_absent")
 def test_zero_threshold(self):self.assertEqual(self.check(request([],[],0))["global"]["minimal_sufficient"][0]["mask"],0)
 def test_empty_nomination(self):self.check(request([{"a":False,"b":0,"c":""}],[]))
 def test_impossible(self):self.check(request([{"c":1}],[],1))
 def test_empty_optional(self):self.check(request([{"a":True,"b":False}],[ ],1),[])
 def test_named_stratum(self):
  r=request([{"a":1,"b":1,"c":1}],[]);r["snapshot"]["strata"].append(dict(stratum_id="y",minimum_complete=1,rows=[{"b":1,"c":1}]));r["uncertain_cells"]=[cell(0,"a","y")];r["snapshot_sha256"]=digest(r["snapshot"]);self.check(r)
 def test_wrong_receipt(self):
  q=bind(request([{"c":1}],[cell(0,"a")])) ;q["availability_receipt_sha256"]="0"*64;p=call(q);self.assertEqual(p.returncode,2);self.assertEqual(json.loads(p.stderr)["error"],"RECEIPT_BINDING")
 def test_unknown_subset(self):
  p=call(bind(request([{"c":1}],[]),["z"]));self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
 def test_duplicate_subset(self):
  p=call(bind(request([{"c":1}],[]),["c","c"]));self.assertEqual(p.returncode,2)
 def test_tamper_refused_before_source_activation(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(P.parents[2]/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l06/availability-certificates/availability_certificates.py"
   target=root/"portable_lattice/l06/availability-robustness/availability_robustness.py"
   marker=root/"marker"
   target.write_bytes(target.read_bytes()+("\nfrom pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode())
   q=subprocess.run([sys.executable,"-I","-B",str(entry)],input=b"{}",capture_output=True)
   self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH");self.assertFalse(marker.exists())
 def test_timestamp_valid_cache_ignored(self):
  r=request([{"c":1}],[cell(0,"a"),cell(0,"b")]);req=bind(r)
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(P.parents[2]/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l06/availability-certificates/availability_certificates.py"
   target=root/"portable_lattice/l06/availability-robustness/availability_robustness.py"
   marker=root/"marker";orig=target.read_bytes();st=target.stat()
   code=("from pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode()
   target.write_bytes(code+b" "*(len(orig)-len(code)));os.utime(target,ns=(st.st_atime_ns,st.st_mtime_ns));py_compile.compile(str(target),doraise=True)
   target.write_bytes(orig);os.utime(target,ns=(st.st_atime_ns,st.st_mtime_ns))
   q=subprocess.run([sys.executable,"-I","-B",str(entry)],input=json.dumps(req).encode(),capture_output=True)
   self.assertEqual(q.returncode,0,q.stderr);self.assertFalse(marker.exists())
 def test_random_oracle(self):
  rng=random.Random(732)
  for _ in range(28):
   rows=[{k:rng.choice([None,0,False,1]) for k in ["a","b","c"] if rng.randrange(3)} for i in range(3)]
   possible=[cell(i,k,state="null" if k in row else "absent") for i,row in enumerate(rows) for k in ["a","b","c"] if row.get(k) is None];rng.shuffle(possible)
   self.check(request(rows,possible[:rng.randrange(min(5,len(possible))+1)],rng.randrange(4)))
if __name__=="__main__":unittest.main()
