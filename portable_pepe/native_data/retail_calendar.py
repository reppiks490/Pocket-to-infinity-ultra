"""Explicit 4-4-5 project reporting calendar; no external calendar writes."""
from datetime import date,timedelta
import re
def day(v):
 if type(v) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",v):raise ValueError("ISO date")
 return date.fromisoformat(v)
def evaluate(a):
 if type(a) is not dict or set(a)!={"year_start","weeks","dates"}:raise ValueError("schema")
 start=day(a["year_start"]);w=a["weeks"];ds=a["dates"]
 if type(w) is not int or w not in (52,53) or type(ds) is not list or len(ds)>366:raise ValueError("bounded inputs")
 try:end=start+timedelta(days=7*w-1)
 except OverflowError as exc:raise ValueError("date bound") from exc
 lengths=[4,4,5]*4;lengths[-1]+=w-52
 periods=[];offset=0
 for p,n in enumerate(lengths,1):
  periods.append(dict(period=p,quarter=(p-1)//3+1,first_week=offset+1,last_week=offset+n,start=(start+timedelta(days=7*offset)).isoformat(),end=(start+timedelta(days=7*(offset+n)-1)).isoformat()))
  offset+=n
 mappings=[]
 for raw in ds:
  d=day(raw)
  if not start<=d<=end:raise ValueError("outside explicitly supplied reporting year")
  off=(d-start).days;week=off//7+1;period=next(p for p in periods if p["first_week"]<=week<=p["last_week"])
  mappings.append(dict(date=raw,week=week,period=period["period"],quarter=period["quarter"],day_of_week=off%7+1,week_of_period=week-period["first_week"]+1))
 return dict(year_start=start.isoformat(),year_end=end.isoformat(),weeks=w,periods=periods,mappings=mappings,scope="Explicit 4-4-5 reporting calendar, optional 53rd week assigned to final period; no inferred company calendar.")
