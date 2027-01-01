"""Independent review of synthetic component coverage. No people or grades."""
from fractions import Fraction as F
import json,random,sys,hashlib,subprocess
from pathlib import Path
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
from score_coverage import audit
assert hashlib.sha256((root/"score_coverage.py").read_bytes()).hexdigest()=="ef751bafb9c961d667b56cadbe1944bf639513cb9eb067ca50113b5f9664c604"
assert hashlib.sha256((root/"score_round.py").read_bytes()).hexdigest()=="1366d051d8b09591711c2c4aba6513b6548fcb9abac5099ebc3eec83ef6e7618"
rng=random.Random(680);cases=fields=0
for n in [0,1,500]+[rng.randrange(1,60) for _ in range(200)]:
 items=[];obs=[];status={};valid={}
 t=F(rng.randrange(10001),100)
 threshold=f"{float(t):.2f}"
 for i in range(n):
  k=f"C{i:03}";m=rng.choice([1,2,4,5,10,20,25,50,100]);w=rng.randrange(1,500)
  items.append(dict(id=k,maximum=m,weight=w))
  st=rng.choice(["absent","missing","null","blank","invalid","observed","observed","observed"])
  status[k]=st
  if st=="absent":continue
  o={"id":k}
  if st=="null":o["earned"]=None
  elif st=="blank":o["earned"]="  "
  elif st=="invalid":o["earned"]=m+1
  elif st=="observed":
   e=rng.randrange(m+1);o["earned"]=e;valid[k]=F(e,m)
  obs.append(o)
 a=dict(items=items,observations=obs,threshold_percent=threshold,places=3,mode="half_up")
 got=audit(a);s=got["summary"];total=sum(i["weight"] for i in items);ow=sum(i["weight"] for i in items if i["id"] in valid);known=sum((i["weight"]*valid[i["id"]] for i in items if i["id"] in valid),F(0))
 lower=known*100/total if total else None;upper=(known+total-ow)*100/total if total else None
 expected={"total_items":n,"observed_items":len(valid),"total_weight":total,"observed_weight":ow,"weight_coverage":str(F(ow,total)) if total else None,"lower_percent":str(lower) if total else None,"upper_percent":str(upper) if total else None,"threshold_state":"no_items" if not total else "guaranteed_meets" if lower>=t else "guaranteed_below" if upper<t else "unresolved"}
 assert all(s[k]==v for k,v in expected.items()),(s,expected)
 if ow:assert F(s["observed_score"]["percent_exact"])==known*100/ow
 else:assert s["observed_score"] is None
 for i in got["items"]:
  k=i["id"];assert i["status"]==status[k];assert (i["score"] is None)==(k not in valid)
  if k in valid:assert F(i["score"]["percent_exact"])==valid[k]*100
  fields+=3
 assert audit(dict(a,items=list(reversed(items)),observations=list(reversed(obs))))==got
 cases+=1
a=json.loads((root/"example.json").read_text())
bad=[dict(a,items=a["items"]+[a["items"][0]]),dict(a,observations=a["observations"]+[a["observations"][0]]),dict(a,observations=[{"id":"not_declared"}]),dict(a,threshold_percent="100.01"),dict(a,places=7),dict(a,mode="bad"),dict(a,items=[dict(a["items"][0],weight=0)]),dict(a,observations=[{"id":"a","earned":[1]}]),dict(a,observations=[{"id":"a","earned":float("inf")}])]
for x in bad:
 try:audit(x)
 except ValueError:pass
 else:raise AssertionError(x)
run=subprocess.run([sys.executable,"-B",str(root/"score_coverage.py")],input=(root/"example.json").read_text(),capture_output=True,text=True,timeout=10,check=True)
assert json.loads(run.stdout)==json.loads((root/"example.expected.json").read_text())
print(json.dumps({"source_pr":680,"head":"ecbc469e26b1273d5924ab17d380b7694613e7b5","synthetic_cases":cases,"reorder_parity_cases":cases,"row_checks":fields,"refusals":len(bad),"cli_exact":True,"scope":"fictional non-personal component completion only","source_sha256":hashlib.sha256((root/"score_coverage.py").read_bytes()).hexdigest()},sort_keys=True))
