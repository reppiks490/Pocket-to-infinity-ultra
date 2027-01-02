"""Literal daily precipitation spell segmentation with explicit gaps."""
from datetime import date,timedelta
from fractions import Fraction as F
import re
def dt(x):
 if type(x) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",x):raise ValueError("ISO date")
 return date.fromisoformat(x)
def rat(x):
 if type(x) is not str or not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,6})?",x):raise ValueError("nonnegative decimal")
 return F(x)
def evaluate(a):
 if type(a) is not dict or set(a)!={"start","end","threshold_mm","records"}:raise ValueError("schema")
 start,end=dt(a["start"]),dt(a["end"]);n=(end-start).days+1;th=rat(a["threshold_mm"])
 if not 1<=n<=366 or th<=0 or type(a["records"]) is not list or len(a["records"])>366:raise ValueError("bounds")
 values={}
 for r in a["records"]:
  if type(r) is not dict or set(r)!={"date","mm"}:raise ValueError("record")
  d=dt(r["date"])
  if d in values or not start<=d<=end:raise ValueError("duplicate or out of range")
  values[d]=rat(r["mm"]) if r["mm"] is not None else None
 runs=[];counts={"wet":0,"dry":0,"missing":0}
 for i in range(n):
  d=start+timedelta(days=i);v=values.get(d);kind="missing" if v is None else "wet" if v>=th else "dry";counts[kind]+=1
  if not runs or runs[-1]["kind"]!=kind:runs.append(dict(kind=kind,start=d.isoformat(),end=d.isoformat(),days=0,total_mm=None if kind=="missing" else F(0)))
  z=runs[-1];z["end"]=d.isoformat();z["days"]+=1
  if v is not None:z["total_mm"]+=v
 for z in runs:
  z["total_mm"]=str(z["total_mm"]) if z["total_mm"] is not None else None
 return dict(days=n,counts=counts,spells=runs,observed_total_mm=str(sum((v for v in values.values() if v is not None),F(0))),scope="Literal historical daily measurements, missing breaks spells; no weather or emergency forecast.")
