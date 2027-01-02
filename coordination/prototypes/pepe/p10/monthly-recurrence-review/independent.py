from monthly_recurrence import evaluate
from datetime import date,timedelta
import random,json,hashlib
r=random.Random(106020)
def last(y,m):
 return (29 if y%4==0 and (y%100!=0 or y%400==0) else 28) if m==2 else (30 if m in (4,6,9,11) else 31)
dates=occ=skips=0
for i in range(384):
 y=r.choice([1900,1999,2000,2024,2100,2400,9990]);m=r.randrange(1,13);a=date(y,m,r.choice([1,15,last(y,m)]));st=a+timedelta(days=r.randrange(0,500));en=date.fromordinal(min(date(9999,12,31).toordinal(),st.toordinal()+r.randrange(0,3300)));k=r.randrange(1,25);pol=r.choice(["skip","clamp"])
 z=evaluate(dict(anchor=a.isoformat(),start=st.isoformat(),end=en.isoformat(),interval_months=k,missing_day_policy=pol))
 expected=[];missing=set()
 for u in range(st.toordinal(),en.toordinal()+1):
  d=date.fromordinal(u);delta=12*(d.year-a.year)+d.month-a.month
  if delta%k:continue
  if a.day>last(d.year,d.month) and pol=="skip":missing.add((d.year,d.month));continue
  if d.day==min(a.day,last(d.year,d.month)):expected.append(dict(date=d.isoformat(),clamped=a.day>last(d.year,d.month),anchor_day=a.day,month_index=delta//k))
 assert z["occurrences"]==expected
 assert z["skipped_months"]==[dict(year=y,month=m,reason="anchor_day_absent") for y,m in sorted(missing)]
 dates+=en.toordinal()-st.toordinal()+1;occ+=len(expected);skips+=len(missing)
a=dict(anchor="2024-01-31",start="2024-02-01",end="2024-04-30",interval_months=1,missing_day_policy="clamp")
bad=[{},dict(a,anchor="2024-02-30"),dict(a,start="2023-01-01"),dict(a,end="2024-01-01"),dict(a,interval_months=True),dict(a,interval_months=25),dict(a,missing_day_policy="guess"),dict(a,end="2050-01-01")]
for b in bad:
 try:evaluate(b)
 except ValueError:continue
 raise AssertionError("accepted invalid")
print(json.dumps(dict(calendars=384,days=dates,occurrences=occ,skipped_months=skips,refusals=len(bad),source_sha256=hashlib.sha256(open("monthly_recurrence.py","rb").read()).hexdigest(),test_sha256=hashlib.sha256(open("test_monthly_recurrence.py","rb").read()).hexdigest())))
