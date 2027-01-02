import random,json,bisect
from datetime import date
from retail_calendar import evaluate
rng=random.Random(10606);total=0
for i in range(384):
 start=date.fromordinal(rng.randrange(date(1800,1,1).toordinal(),date(2200,1,1).toordinal()));w=52+i%2
 first=start.toordinal()
 # independent day cutoffs, fixed four-quarter layout.
 cuts=[28,56,91,119,147,182,210,238,273,301,329,7*w]
 offsets=list(range(w*7)) if i%11==0 else sorted(set([0,w*7-1]+[rng.randrange(w*7) for _ in range(40)]))
 for q in range(0,len(offsets),180):
  d=offsets[q:q+180];ds=[date.fromordinal(first+j).isoformat() for j in d]
  z=evaluate(dict(year_start=start.isoformat(),weeks=w,dates=ds))
  assert len(z["periods"])==12 and z["year_end"]==date.fromordinal(first+w*7-1).isoformat()
  old=0
  for p,end in zip(z["periods"],cuts):
   assert p["start"]==date.fromordinal(first+old).isoformat() and p["end"]==date.fromordinal(first+end-1).isoformat();old=end
  for k,row in zip(d,z["mappings"]):
   p=bisect.bisect_right(cuts,k)+1;prior=cuts[p-2] if p>1 else 0
   assert row["period"]==p and row["quarter"]==(p+2)//3 and row["week"]==k//7+1 and row["day_of_week"]==k%7+1 and row["week_of_period"]==(k-prior)//7+1
   total+=1
print(json.dumps(dict(calendars=384,mapped_dates=total,seed=10606,reference="fixed day cutoffs and independent ordinal arithmetic")))
