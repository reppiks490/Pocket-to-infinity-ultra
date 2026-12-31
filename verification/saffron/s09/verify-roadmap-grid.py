"""Independent exact typed cells for 40 task/40 group and serial models."""
import hashlib,json,csv,io
from datetime import date,timedelta
from fractions import Fraction
from pathlib import Path
from collections import Counter
PINS={"roadmap_observation.py":"bdaca2cf7c902d1601dafd4c8abea093085a4745c38ddd54c399de84bd315979","roadmap_csv.py":"97bd419493ab8f5943647d84634e371915c40cfd1204a1fd791f4338fb66a034","roadmap.py":"52892678a7896403e8239cd9942dd83c19b0cabf93a78ba0c787201d5836d9d4"}
for f,h in PINS.items():assert hashlib.sha256(Path(__file__).with_name(f).read_bytes()).hexdigest()==h
from roadmap_csv import export_csv,verify_csv
H="kind key value id title owner owner_key planned_start planned_finish planned_days model_wait_days state reported_days variance_days".split()
ST=["not_supplied","missing_value","reported_null","invalid","recorded_zero","recorded_positive"]
def enc(v):return "n:" if v is None else ("i:" if type(v) is int else "s:")+str(v)
def dg(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode()).hexdigest()
def summarize(rr):
 counts=Counter(t["state"] for t in rr);vals=[t["reported_days"] for t in rr if t["reported_days"] is not None]
 return dict(tasks=len(rr),observed_tasks=len(vals),coverage_fraction=str(Fraction(len(vals),len(rr))),planned_days_all=len(rr),planned_days_matched=len(vals),reported_days=sum(vals) if vals else None,variance_days=sum(vals)-len(vals) if vals else None,states={k:counts[k] for k in ST})
def flat(s):return {**{k:v for k,v in s.items() if k!="states"},**{"state."+k:s["states"][k] for k in ST}}
out=[]
for serial in (False,True):
 tasks=[];obs=[];expected=[];model=[];dates=[];day=date(2026,12,28)
 while len(dates)<40:
  if day.weekday()<5 and day.isoformat()!="2027-01-01":dates.append(day.isoformat())
  day+=timedelta(days=1)
 for i in range(40):
  id=f"T{i:02}";title=['=title, "é" 🐸','e\u0301 label','普通 label'][i%3];owner="A" if serial else f"Owner {i:02}"
  t=dict(id=id,title=title,owner=owner,days=1,depends=[]);tasks.append(t)
  st=ST[i%6];v=0 if st=="recorded_zero" else 2 if st=="recorded_positive" else None
  if st!="not_supplied":obs.append({"id":id,**({} if st=="missing_value" else {"reported_days":True if st=="invalid" else v})})
  d=dates[i] if serial else dates[0];wait=i if serial else 0;model.append(dict(t,start=d,finish=d,wait_days=wait))
  expected.append(dict(id=id,title=title,owner=owner,owner_key=owner.lower(),planned_start=d,planned_finish=d,planned_days=1,model_wait_days=wait,state=st,reported_days=v,variance_days=v-1 if v is not None else None))
 n=40 if serial else 1
 p={"start":dates[0],"holidays":["2027-01-01"],"tasks":tasks}
 modeled=dict(start=dates[0],finish=dates[n-1],holidays=p["holidays"],workdays=n,lower_bound_days=n,tasks=model)
 summary=summarize(expected);groups=[dict(owner_key=k,summary=summarize([x for x in expected if x["owner_key"]==k])) for k in sorted({x["owner_key"] for x in expected})]
 r=dict(schema="roadmap-observation-v1",source_sha256=PINS["roadmap.py"],modeled_plan_sha256=dg(modeled),modeled_workdays=n,modeled_lower_bound_days=n,summary=summary,tasks=expected,owner_groups=groups,scope="Caller-reported effort days only; not observed elapsed time, completion, forecast or optimized schedule. Owner keys follow planning label convention, not identity inference.")
 meta={k:r[k] for k in ("schema","source_sha256","modeled_plan_sha256","modeled_workdays","modeled_lower_bound_days")};meta.update(flat(summary));meta["canonical_observation_sha256"]=dg(r)
 grid=[]
 def row(**kw):grid.append([enc(kw.get(k)) for k in H])
 for k,v in meta.items():row(kind="meta",key=k,value=v)
 for g in groups:
  for k,v in flat(g["summary"]).items():row(kind="group",key=k,value=v,owner_key=g["owner_key"])
 for x in expected:row(kind="task",**x)
 a={"plan":p,"observations":obs};s=export_csv(a);parsed=list(csv.reader(io.StringIO(s,newline=""),strict=True))
 assert parsed==[H]+grid,(serial,len(parsed),len(grid))
 assert s==export_csv({"plan":dict(p,tasks=list(reversed(tasks))),"observations":list(reversed(obs))})
 try:verify_csv(a,s.replace("s:recorded_zero","s:recorded_positive",1))
 except ValueError:pass
 else:raise AssertionError("changed state accepted")
 out.append(dict(serial=serial,groups=len(groups),data_rows=len(grid),data_cells=len(grid)*len(H),sha256=hashlib.sha256(s.encode()).hexdigest(),bytes=len(s.encode()),canonical_digest=dg(r),reverse_exact=True,changed_state_refused=True))
print(json.dumps(dict(pins=PINS,cases=out,grade="actual isolated typed grid, not spreadsheet rendering or actual effort"),indent=2,sort_keys=True))
