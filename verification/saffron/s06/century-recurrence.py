import json,hashlib,sys
from pathlib import Path
from planning_ops import recurrence,business_offset,business_days
cases=[]
def check(id,fn,args,want,fields=None):
 try:
  r=fn(args);actual={k:r[k] for k in fields} if fields else r
 except ValueError:actual='refused'
 cases.append(dict(id=id,args=args,expected=want,actual=actual,pass_=actual==want))
fields=['dates','returned','truncated','skipped_missing_month_day']
def rec(id,start,through,interval,cap,dates,skips,trunc):
 check(id,recurrence,dict(start=start,through=through,frequency='monthly',interval=interval,max_occurrences=cap),dict(dates=dates,returned=len(dates),truncated=trunc,skipped_missing_month_day=skips),fields)
rec('leap-anchor-century-nonleap','2096-02-29','2100-03-01',12,10,['2096-02-29'],4,False)
rec('leap-anchor-cap-no-next-valid','2096-02-29','2100-03-01',12,1,['2096-02-29'],4,False)
rec('month-end-cap-through-before-next','2024-01-31','2024-05-30',1,2,['2024-01-31','2024-03-31'],2,False)
rec('month-end-cap-through-next','2024-01-31','2024-05-31',1,2,['2024-01-31','2024-03-31'],2,True)
rules=dict(weekend=[],holidays=['2100-02-28'])
for id,start,off,end in [('signed-forward','2100-02-27',1,'2100-03-01'),('signed-reverse','2100-03-01',-1,'2100-02-27')]:
 check(id,business_offset,dict(start=start,offset=off,**rules),dict(date=end,calendar_days_traversed=2,result_is_business_day=True),['date','calendar_days_traversed','result_is_business_day'])
check('inclusive-century-interval',business_days,dict(start='2100-02-28',end='2100-03-01',weekend=[],holidays=[]),dict(dates=['2100-02-28','2100-03-01'],inclusive_calendar_days=2),['dates','inclusive_calendar_days'])
check('out-of-supported-date-range',business_offset,dict(start='2100-12-31',offset=1,weekend=[],holidays=[]),'refused')
# Incorrect every-four-years leap rule would introduce a second occurrence; clamp would introduce Feb28.
assert cases[0]['actual']['dates']!=['2096-02-29','2100-02-29'] and cases[0]['actual']['dates']!=['2096-02-29','2097-02-28','2098-02-28','2099-02-28','2100-02-28']
print(json.dumps(dict(target_commit='b5a2ec877391b710e84a3487b6f91e3673b2d107',target_sha256=hashlib.sha256(Path('planning_ops.py').read_bytes()).hexdigest(),python=sys.version,scope='bounded timezone-free Gregorian recurrence and offset; no calendar service or timezone invocation',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
