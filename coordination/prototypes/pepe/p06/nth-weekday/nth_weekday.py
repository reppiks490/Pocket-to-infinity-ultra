"""Literal nth weekday of eligible civil months, no calendar writes."""
from datetime import date
from calendar import monthrange
import re
def dt(s):
 if type(s) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",s):raise ValueError("ISO date")
 return date.fromisoformat(s)
def evaluate(a):
 if type(a) is not dict or set(a)!={"anchor","start","end","interval_months","weekday","ordinal"}:raise ValueError("schema")
 anchor,start,end=map(dt,(a["anchor"],a["start"],a["end"]))
 k,w,n=a["interval_months"],a["weekday"],a["ordinal"]
 if type(k) is not int or not 1<=k<=24 or type(w) is not int or not 0<=w<=6 or type(n) is not int or not 1<=n<=5 or not anchor<=start<=end:raise ValueError("bounded schedule")
 am=(anchor.year-1)*12+anchor.month-1;sm=(start.year-1)*12+start.month-1;em=(end.year-1)*12+end.month-1
 if em-sm>239:raise ValueError("window bound")
 rows=[];skips=[]
 for m in range(sm+(am-sm)%k,em+1,k):
  y,month=divmod(m,12);y+=1;month+=1
  first=date(y,month,1).weekday();d=1+(w-first)%7+7*(n-1)
  if d>monthrange(y,month)[1]:skips.append(dict(year=y,month=month,reason="ordinal_absent"));continue
  v=date(y,month,d)
  if start<=v<=end:rows.append(dict(date=v.isoformat(),month_index=(m-am)//k))
 return dict(anchor=anchor.isoformat(),start=start.isoformat(),end=end.isoformat(),interval_months=k,weekday=w,ordinal=n,occurrences=rows,skipped_months=skips,scope="Literal nth weekday of a civil month; no external calendar actions.")
