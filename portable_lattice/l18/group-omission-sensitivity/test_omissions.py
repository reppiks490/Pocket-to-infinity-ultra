import copy,hashlib,itertools,json,random,subprocess,sys,unittest,tempfile,shutil,py_compile,os
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).resolve().parent
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def original(items):
 claims=[];mapping=[]
 for i,(g,lo,hi) in enumerate(items):
  s="s"+str(i);claims.append(dict(lower=str(lo),upper=str(hi),measurement_id="m",revision_id="rev-"+s,source_id=s,unit="u",window_start="2026-01-01T00:00:00Z",window_end="2026-01-01T00:00:01Z"));mapping.append(dict(source_id=s,dependence_group_id=g))
 return dict(group_id="synthetic",claims=claims,source_groups=mapping)
def bind(items,noms,k):
 r=original(items)
 q=subprocess.run([sys.executable,"-I","-B",str(P.parent/"dependence-frontier/group_frontier.py")],input=json.dumps(r).encode(),capture_output=True)
 assert q.returncode==0,q.stderr
 return dict(group_frontier_request=r,group_frontier_receipt_sha256=digest(json.loads(q.stdout)),nominated_groups=noms,target_k=str(k))
def call(r,raw=None,entry=None):
 return subprocess.run([sys.executable,"-I","-B",str(entry or P/"group_omission_sensitivity.py")],input=raw if raw is not None else json.dumps(r).encode(),capture_output=True)
def oracle(items,k):
 # independent group-subset union of compatible source interval intersections
 groups=sorted(set(g for g,l,h in items));per=[]
 for keys in itertools.combinations(groups,k):
  for chosen in itertools.product(*[[(F(l),F(h)) for g,l,h in items if g==key] for key in keys]):
   a,b=max(x[0] for x in chosen),min(x[1] for x in chosen)
   if a<=b:per.append((a,b))
 result=[]
 for a,b in sorted(per):
  if result and a<=result[-1][1]:result[-1][1]=max(result[-1][1],b)
  else:result.append([a,b])
 return [[str(a),str(b)] for a,b in result]
def maximum(items):return max(k for k in range(1,len(set(g for g,_,_ in items))+1) if oracle(items,k))
class Test(unittest.TestCase):
 def check(self,items,noms,k):
  r=bind(items,noms,k);q=call(r);self.assertEqual(q.returncode,0,q.stderr);x=json.loads(q.stdout)
  self.assertEqual(x["baseline"]["target_regions"],oracle(items,k))
  m=maximum(items);self.assertEqual(x["baseline"]["maximum_groups"],m);self.assertEqual(x["baseline"]["maximum_regions"],oracle(items,m))
  for v in x["scenarios"]:
   g=v["omitted_group"];remain=[t for t in items if t[0]!=g]
   if len(remain)<2:
    self.assertEqual(v["status"],"unsupported_fewer_than_two_sources");self.assertIsNone(v["target_regions"]);continue
   n=maximum(remain);self.assertEqual(v["maximum_groups"],n);self.assertEqual(v["maximum_regions"],oracle(remain,n));self.assertEqual(v["target_regions"],oracle(remain,k))
   for block in v["original_maximum_regions"]:
    for a in block["atoms"]:
     lo,hi=F(a["lower"]),F(a["upper"]);w=(lo+hi)/2
     supports=set(g for g,l,h in remain if F(l)<=w<=F(h));self.assertEqual(a["retained_at_target"],len(supports)>=k)
  return x
 def test_stable_max_loses_region(self):
  x=self.check([("A",0,0),("B",0,0),("C",2,2),("D",2,2)],["A"],2)
  s=x["scenarios"][0];self.assertEqual(s["maximum_groups"],2);self.assertEqual(s["maximum_regions"],[["2","2"]]);self.assertEqual([z["status"] for z in s["original_maximum_regions"]],["lost","retained"])
 def test_closed_region_with_changed_maximum(self):
  x=self.check([("A",0,2),("B",0,2),("C",1,2),("A",0,1)],["C"],2)
  self.assertEqual(x["scenarios"][0]["original_maximum_regions"][0]["status"],"retained")
  y=self.check([("A",0,2),("B",0,2),("C",0,1)],["A"],2)
  self.assertEqual(y["scenarios"][0]["maximum_regions"],[["0","1"]])
 def test_multi_source_group_omission(self):
  x=self.check([("A",0,2),("A",1,3),("B",0,2),("C",2,4)],["A"],2)
  self.assertEqual(x["scenarios"][0]["remaining_source_count"],2)
 def test_unsupported_single(self):
  self.check([("A",0,2),("A",1,2),("B",1,2)],["A"],1)
 def test_unsupported_zero(self):self.check([("A",0,1),("A",1,2)],["A"],1)
 def test_touching(self):self.check([("A",0,1),("B",1,2),("C",1,1)],["C"],2)
 def test_empty_target_region(self):self.check([("A",0,0),("B",1,1),("C",2,2)],["A"],3)
 def test_none_nominated(self):self.check([("A",0,1),("B",0,1)],[],2)
 def test_receipt_and_nomination_refusals(self):
  for key,value in [("group_frontier_receipt_sha256","0"*64),("nominated_groups",["Z"]),("nominated_groups",["A","A"]),("target_k","0"),("target_k","01"),("target_k",1)]:
   r=bind([("A",0,1),("B",0,1)],["A"],1);r[key]=value;q=call(r);self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
 def test_maximum_can_fall_and_coordinates_expand(self):
  x=self.check([("A",0,0),("B",0,2),("C",2,2)],["A"],1)
  self.assertEqual(x["scenarios"][0]["maximum_regions"],[["2","2"]])
  y=self.check([("A",0,0),("B",0,2),("C",0,0),("D",2,2)],["A"],2)
  self.assertEqual(y["scenarios"][0]["maximum_groups"],2);self.assertEqual(y["scenarios"][0]["maximum_regions"],[["0","0"],["2","2"]])
 def test_nomination_cap(self):
  items=[(str(i),0,1) for i in range(9)]
  q=call(bind(items,[str(i) for i in range(9)],1));self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"NOMINATION_GATE")
  self.check(items,[str(i) for i in range(8)],1)
 def test_tamper_refused_before_source_activation(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(P.parents[2]/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l18/group-omission-sensitivity/group_omission_sensitivity.py"
   target=root/"portable_lattice/l18/dependence-frontier/group_frontier.py";marker=root/"marker"
   target.write_bytes(target.read_bytes()+("\nfrom pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode())
   q=call({},entry=entry);self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH");self.assertFalse(marker.exists())
 def test_timestamp_valid_cache_ignored(self):
  r=bind([("A",0,1),("B",0,1),("C",1,2)],["A"],1)
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(P.parents[2]/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l18/group-omission-sensitivity/group_omission_sensitivity.py"
   target=root/"portable_lattice/l18/dependence-frontier/group_frontier.py"
   marker=root/"marker";orig=target.read_bytes();st=target.stat()
   code=("from pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode()
   target.write_bytes(code+b" "*(len(orig)-len(code)));os.utime(target,ns=(st.st_atime_ns,st.st_mtime_ns));py_compile.compile(str(target),doraise=True)
   target.write_bytes(orig);os.utime(target,ns=(st.st_atime_ns,st.st_mtime_ns))
   q=call(r,entry=entry);self.assertEqual(q.returncode,0,q.stderr);self.assertFalse(marker.exists())
 def test_seeded_oracle(self):
  rng=random.Random(992)
  for i in range(28):
   items=[(str(rng.randrange(3)),a:=rng.randrange(-4,5),a+rng.randrange(4)) for _ in range(rng.randrange(2,7))]
   groups=sorted(set(g for g,_,_ in items));self.check(items,groups,rng.randrange(1,len(groups)+1))
if __name__=="__main__":unittest.main()
