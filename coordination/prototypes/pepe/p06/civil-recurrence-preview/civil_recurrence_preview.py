"""Bounded civil-date recurrence preview. Static CSV only; no calendar writes."""
import csv,datetime as dt,io,json,re,sys
def date(v):
 if type(v) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",v):raise ValueError("date")
 return dt.date.fromisoformat(v)
def integer(v,a,b):
 if type(v) is not int or not a<=v<=b:raise ValueError("integer bound")
 return v
def evaluate(a):
 if type(a) is not dict or set(a)!={"anchor","start","end","interval_weeks","weekdays","exclude","include"}:raise ValueError("schema")
 anchor,start,end=map(date,(a["anchor"],a["start"],a["end"]))
 if anchor>start or not 0<=(end-start).days<=1095 or (end-anchor).days>3660:raise ValueError("horizon")
 k=integer(a["interval_weeks"],1,52);days=a["weekdays"]
 if type(days) is not list or not 1<=len(days)<=7 or len(set(integer(x,1,7) for x in days))!=len(days):raise ValueError("weekdays")
 def ex(key):
  x=a[key]
  if type(x) is not list or len(x)>256:raise ValueError("exception list")
  z=set(map(date,x))
  if len(z)!=len(x) or any(d<start or d>end for d in z):raise ValueError("exception outside preview or duplicate")
  return z
 omit,extra=ex("exclude"),ex("include")
 if omit&extra:raise ValueError("conflicting exceptions")
 monday=anchor-dt.timedelta(days=anchor.isoweekday()-1)
 base=set()
 for i in range((end-start).days+1):
  d=start+dt.timedelta(days=i)
  if ((d-monday).days//7)%k==0 and d.isoweekday() in days:base.add(d)
 if omit-base:raise ValueError("excluded non-occurrence")
 if extra&base:raise ValueError("included existing occurrence")
 rows=[{"date":d.isoformat(),"origin":"included" if d in extra else "regular"} for d in sorted((base-omit)|extra)]
 out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=["date","origin"],lineterminator="\n");w.writeheader();w.writerows(rows)
 return {"preview":rows,"base_count":len(base),"excluded_count":len(omit),"included_count":len(extra),"count":len(rows),"csv":out.getvalue(),"scope":"static civil dates; no timezone, alarms, live calendar or dispatch"}
if __name__=="__main__":
 try:
  s=sys.stdin.read(65537)
  if len(s)>65536:raise ValueError("input size")
  def pairs(x):
   d={}
   for k,v in x:
    if k in d:raise ValueError("duplicate key")
    d[k]=v
   return d
  print(json.dumps(evaluate(json.loads(s,object_pairs_hook=pairs)),sort_keys=True))
 except (ValueError,TypeError,OverflowError,RecursionError):raise SystemExit(2)
