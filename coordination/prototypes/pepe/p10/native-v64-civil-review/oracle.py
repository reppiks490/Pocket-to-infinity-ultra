"""Independent ordinal-based civil occurrence preview validation."""
import random,datetime as dt,json,io,csv
from civil_recurrence_preview import evaluate
R=random.Random(6406);D=dt.date
def iso(o):return D.fromordinal(o).isoformat()
def base(anchor,start,end,k,days):
 # Gregorian ordinal 1 is Monday. Solve active-period offsets directly.
 week=(anchor-1)//7; origin=week*7+1
 return sorted(x for j in range(0,(end-origin)//7+1,k) for offset in days for x in [origin+j*7+offset-1] if start<=x<=end)
cases=[(1,1,1,1,[1]),(D(9999,12,1).toordinal(),D(9999,12,1).toordinal(),D(9999,12,31).toordinal(),1,[1,2,3,4,5,6,7]),(D(2024,2,1).toordinal(),D(2024,2,28).toordinal(),D(2024,3,1).toordinal(),1,[4]),(D(2020,1,1).toordinal(),D(2020,1,1).toordinal(),D(2020,1,1).toordinal()+1095,52,[1,7])]
for _ in range(256):
 a=R.randrange(1,D(9990,1,1).toordinal());s=a+R.randrange(1000);e=s+R.randrange(1096);k=R.randrange(1,53);days=R.sample(range(1,8),R.randrange(1,8));cases.append((a,s,e,k,days))
checks=rows=0
for a,s,e,k,days in cases:
 b=base(a,s,e,k,days);non=sorted(set(range(s,e+1))-set(b));omit=R.sample(b,min(len(b),R.randrange(8)));extra=R.sample(non,min(len(non),R.randrange(8)))
 params=dict(anchor=iso(a),start=iso(s),end=iso(e),interval_weeks=k,weekdays=days,exclude=list(map(iso,omit)),include=list(map(iso,extra)))
 z=evaluate(params);want=[dict(date=iso(v),origin='included' if v in extra else 'regular') for v in sorted((set(b)-set(omit))|set(extra))]
 assert z['preview']==want and list(csv.DictReader(io.StringIO(z['csv'])))==want;checks+=2+4*len(want);rows+=len(want)
 assert z['base_count']==len(b) and z['excluded_count']==len(omit) and z['included_count']==len(extra) and z['count']==len(want);checks+=4
default=dict(anchor='2024-02-26',start='2024-02-29',end='2024-03-10',interval_weeks=1,weekdays=[4],exclude=[],include=[])
bad=[dict(interval_weeks=0),dict(interval_weeks=53),dict(weekdays=[True]),dict(weekdays=[4,4]),dict(exclude=['2024-03-01']),dict(include=['2024-02-29']),dict(exclude=['2024-02-29'],include=['2024-02-29']),dict(start='2024-02-30'),dict(include=['2024-03-11']),dict(include=['2024-03-01']*2),dict(end='2028-01-01')]
for patch in bad:
 try:evaluate(dict(default,**patch))
 except (ValueError,TypeError,OverflowError):pass
 else:raise AssertionError(patch)
print(json.dumps(dict(cases=len(cases),rows=rows,field_checks=checks,expected_refusals=len(bad),scope="static supplied civil dates only; no scheduled actions or calendar writes"),sort_keys=True))
