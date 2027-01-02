"""Static monthly civil-date schedule with explicit missing-day policy."""
from datetime import date
from calendar import monthrange
import re
def dt(s):
 if type(s) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",s):raise ValueError("ISO date")
 return date.fromisoformat(s)
def evaluate(a):
 if type(a) is not dict or set(a)!={"anchor","start","end","interval_months","missing_day_policy"}:raise ValueError("schema")
 anchor,start,end=map(dt,(a["anchor"],a["start"],a["end"]));k=a["interval_months"];policy=a["missing_day_policy"]
 if type(k) is not int or not 1<=k<=24 or policy not in ("skip","clamp") or not anchor<=start<=end:raise ValueError("bounded schedule")
 am=(anchor.year-1)*12+anchor.month-1;sm=(start.year-1)*12+start.month-1;em=(end.year-1)*12+end.month-1
 if em-sm>239:raise ValueError("window bound")
 offset=sm-am;begin=sm+(k-offset%k)%k;rows=[];skipped=[]
 for m in range(begin,em+1,k):
  y,month=divmod(m,12);y+=1;month+=1;last=monthrange(y,month)[1]
  if anchor.day>last and policy=="skip":
   skipped.append(dict(year=y,month=month,reason="anchor_day_absent"));continue
  d=date(y,month,min(anchor.day,last))
  if start<=d<=end:rows.append(dict(date=d.isoformat(),clamped=anchor.day>last,anchor_day=anchor.day,month_index=(m-am)//k))
 return dict(anchor=anchor.isoformat(),start=start.isoformat(),end=end.isoformat(),interval_months=k,missing_day_policy=policy,occurrences=rows,skipped_months=skipped,scope="Static literal monthly civil-date preview, no external calendar write or alarm.")
