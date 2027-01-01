import itertools,json,hashlib,random,subprocess,sys,unittest,tempfile,shutil,copy
from pathlib import Path
P=Path(__file__).resolve().parent
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def call(path,q):return subprocess.run([sys.executable,"-I","-B",str(path)],input=canon(q),capture_output=True)
def invoke(path,q):
 p=call(path,q);assert p.returncode==0,p.stderr;return json.loads(p.stdout)
def mapping(src,dst,version,assigned):return dict(source_vocab=src,target_vocab=dst,selected_version=version,cardinality="many_to_one",edges=[dict(source=s,target=t,version=version) for s,t in zip(src,assigned)])
def common(src,m1,m2,targets1,targets2,hi=1,lo=0):
 bounds=[dict(category=k,lower=lo,upper=hi) for k in src];q=dict(source_vocab=src,source_bounds=bounds)
 for name,m,ts in [("before",m1,targets1),("after",m2,targets2)]:
  target_totals=[dict(category=k,count=n) for k,n in zip(m["target_vocab"],ts)];b=dict(mapping=m,target_totals=target_totals,source_bounds=bounds);q[name]=dict(mapping=m,target_totals=target_totals,receipt_sha256=digest(invoke(P.parent/"reverse-mass-bounds/reverse_mass_bounds.py",b)))
 return q
def bind(q,blo=0,bhi=1,total=(1,1),intervals=None):
 intervals=intervals or {s:[dict(category=x["category"],lower=blo,upper=bhi) for x in q[s]["target_totals"]] for s in ("before","after")}
 c=invoke(P.parent/"common-mass/common_mass.py",q)
 return dict(common_request=q,common_receipt_sha256=digest(c),target_intervals=intervals,total_mass_interval=dict(lower=total[0],upper=total[1]))
def impossible():
 s=["a","b","c"];t=["x","y"]
 return common(s,mapping(s,t,"v1",["x","x","y"]),mapping(s,t,"v2",["x","y","x"]),[0,1],[0,1])
def key(v):return (type(v).__name__,json.dumps(v,ensure_ascii=True,separators=(",",":")))
def oracle(r):
 q=r["common_request"];src=q["source_bounds"];t=r["total_mass_interval"];keys=[key(x["category"]) for x in src];sides=("before","after");maps=[{key(e["source"]):key(e["target"]) for e in q[s]["mapping"]["edges"]} for s in sides];totals=[{key(x["category"]):x["count"] for x in q[s]["target_totals"]} for s in sides];intervals=[{key(x["category"]):(x["lower"],x["upper"]) for x in r["target_intervals"][s]} for s in sides]
 out={k:[] for k in ("before_exact","after_exact","joint_exact","before_interval","after_interval","joint_interval")}
 for v in itertools.product(*(range(x["lower"],x["upper"]+1) for x in src)):
  reports=[];flags=[];exact=[]
  for i in range(2):
   p={k:sum(n for x,n in zip(keys,v) if maps[i][x]==k) for k in totals[i]};reports.append(p);exact.append(p==totals[i]);flags.append(t["lower"]<=sum(v)<=t["upper"] and all(lo<=p[k]<=hi for k,(lo,hi) in intervals[i].items()))
  for mode,fs in [("exact",exact),("interval",flags)]:
   for i,name in enumerate(sides):
    if fs[i]:out[name+"_"+mode].append((sum(v),reports))
   if all(fs):out["joint_"+mode].append((sum(v),reports))
 return out
class Test(unittest.TestCase):
 def check(self,r):
  p=call(P/"interval_reconciliation.py",r);self.assertEqual(p.returncode,0,p.stderr);x=json.loads(p.stdout);o=oracle(r)
  for name,values in o.items():
   z=x["domains"][name];self.assertEqual(z["vector_count"],len(values));self.assertEqual(z["total_mass_bounds"],None if not values else dict(min=min(v[0] for v in values),max=max(v[0] for v in values)))
   for sid,report in z["target_projections"].items():
    i=("before","after").index(sid);self.assertEqual(report["distinct_target_tuple_count"],len({tuple(sorted(v[1][i].items())) for v in values}))
    for row in report["target_bounds"]:
     item=row["category"];value=int(item["value"]) if item["type"]=="integer" else item["value"];k=key(value);self.assertEqual(row["attainable"],None if not values else dict(min=min(v[1][i][k] for v in values),max=max(v[1][i][k] for v in values)))
   if name.startswith("joint"):self.assertEqual(z["paired_target_tuple_count"],len({tuple(tuple(sorted(d.items())) for d in v[1]) for v in values}))
  for domain in ("before","after","joint"):
   self.assertEqual(x["newly_admitted_counts"][domain],len(o[domain+"_interval"])-len(o[domain+"_exact"]))
  return x
 def test_exact_infeasible_interval_joint_three(self):
  q=impossible();x=self.check(bind(q));self.assertEqual(x["domains"]["joint_exact"]["vector_count"],0);self.assertEqual(x["domains"]["joint_interval"]["vector_count"],3)
  narrow={s:[dict(category=t["category"],lower=t["count"],upper=t["count"]) for t in q[s]["target_totals"]] for s in ("before","after")}
  y=self.check(bind(q,intervals=narrow));self.assertEqual(y["domains"]["joint_interval"]["vector_count"],0)
 def test_typed_categories(self):
  s=[True,1,1.0,"1"];a=[True,1];b=[1.0,"1"];q=common(s,mapping(s,a,"v1",[True,True,1,1]),mapping(s,b,"v2",[1.0,"1",1.0,"1"]),[1,1],[1,1]);self.check(bind(q,bhi=2,total=(2,2)))
 def test_distinct_total_bounds(self):
  s=["a","b"];t=["x"];q=common(s,mapping(s,t,"v1",t*2),mapping(s,t,"v2",t*2),[0],[2]);self.check(bind(q,bhi=2,total=(0,2)))
 def test_zero_and_large_integer(self):
  s=["a"];t=["x"];v=2**53+1;q=common(s,mapping(s,t,"v1",t),mapping(s,t,"v2",t),[v],[v],lo=v,hi=v);x=self.check(bind(q,blo=v,bhi=v,total=(v,v)));self.assertEqual(x["domains"]["joint_interval"]["total_mass_bounds"],dict(min=v,max=v))
 def test_refusals(self):
  r=bind(impossible());p=call(P/"interval_reconciliation.py",{**r,"common_receipt_sha256":"0"*64});self.assertEqual(p.returncode,2)
  for mutation in (lambda x:x["target_intervals"]["before"].pop(),lambda x:x["target_intervals"]["before"][0].update(lower=1),lambda x:x["total_mass_interval"].update(lower=2),lambda x:x["target_intervals"]["before"].append(dict(category="x",lower=0,upper=1))):
   q=copy.deepcopy(r);mutation(q);p=call(P/"interval_reconciliation.py",q);self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
 def test_full_256_vector_cap_and_no_source_values(self):
  s=["SECRET_SRC_"+str(i) for i in range(4)];t=["x"];q=common(s,mapping(s,t,"v1",t*4),mapping(s,t,"v2",t*4),[6],[6],hi=3);r=bind(q,bhi=12,total=(0,12));x=self.check(r);self.assertEqual(x["candidate_vector_count"],256);self.assertEqual(x["domains"]["joint_interval"]["vector_count"],256);self.assertNotIn("SECRET_SRC",json.dumps(x))
  r["common_request"]["source_bounds"][0]["upper"]=4;p=call(P/"interval_reconciliation.py",r);self.assertEqual(p.returncode,2)
 def test_negative_real_zero_interval_refusal(self):
  s=["a"];t=[0.0];q=common(s,mapping(s,t,"v1",t),mapping(s,t,"v2",t),[1],[1]);r=bind(q);r["target_intervals"]["before"][0]["category"]=-0.0;p=call(P/"interval_reconciliation.py",r);self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
 def test_tamper_refused_before_activation(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(P.parents[2]/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l08/target-interval-reconciliation/interval_reconciliation.py";target=root/"portable_lattice/l08/common-mass/common_mass.py";marker=root/"marker"
   target.write_bytes(target.read_bytes()+("\nfrom pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode())
   q=call(entry,{});self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH");self.assertFalse(marker.exists())
 def test_seeded_oracle(self):
  rng=random.Random(38);s=["a","b","c"];t=["x","y"]
  for _ in range(16):
   a=["x","y",rng.choice(t)];b=["y","x",rng.choice(t)];n1=[rng.randrange(2),rng.randrange(2)];n2=[rng.randrange(2),rng.randrange(2)]
   q=common(s,mapping(s,t,"v1",a),mapping(s,t,"v2",b),n1,n2);self.check(bind(q,bhi=2,total=(0,3)))
if __name__=="__main__":unittest.main()
