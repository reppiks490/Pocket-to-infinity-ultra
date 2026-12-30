"""Fixed, bounded planning calculations; no calendar changes or task dispatch."""
import calendar
import datetime as dt
import re
from zoneinfo import ZoneInfo
ZONES=('UTC','America/Chicago','America/New_York','America/Los_Angeles','Europe/London','Europe/Paris','Asia/Tokyo','Asia/Kolkata','Australia/Sydney')
DAY=dt.timedelta(days=1)
def require(ok):
    if not ok:raise ValueError('invalid bounded planning input')
def fields(a,required,optional=()):
    require(type(a) is dict and set(required)<=set(a)<=set(required)|set(optional))
def integer(v,lo,hi):require(type(v) is int and lo<=v<=hi);return v
def date(v):
    require(type(v) is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',v) is not None)
    d=dt.date.fromisoformat(v);require(1970<=d.year<=2100);return d
def checked_date(d):require(1970<=d.year<=2100);return d
def timezones(a):
    fields(a,('local','source_zone','target_zone'),('fold',))
    s=a['local'];require(type(s) is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}',s) is not None)
    local=dt.datetime.fromisoformat(s);checked_date(local.date())
    require(type(a['source_zone']) is str and a['source_zone'] in ZONES and type(a['target_zone']) is str and a['target_zone'] in ZONES)
    src=ZoneInfo(a['source_zone']);dest=ZoneInfo(a['target_zone'])
    valid={}
    for fold in (0,1):
        aware=local.replace(tzinfo=src,fold=fold);utc=aware.astimezone(dt.timezone.utc);back=utc.astimezone(src)
        if back.replace(tzinfo=None)==local and back.fold==fold:valid[fold]=(aware,utc)
    require(bool(valid))
    if 'fold' in a:
        fold=integer(a['fold'],0,1);require(fold in valid)
    else:
        require(len(valid)==1);fold=next(iter(valid))
    aware,utc=valid[fold];out=utc.astimezone(dest)
    checked_date(utc.date());checked_date(out.date())
    return {'source_zone':a['source_zone'],'target_zone':a['target_zone'],'source':aware.isoformat(),'source_fold':fold,'utc':utc.isoformat(),'target':out.isoformat(),'target_fold':out.fold,'ambiguous_source':len(valid)==2,'scope':'Installed IANA timezone database; no scheduling or calendar writes'}
def business_rules(a):
    weekends=a['weekend'];holidays=a['holidays']
    require(type(weekends) is list and len(weekends)<=6 and all(type(x) is int and 0<=x<=6 for x in weekends) and len(set(weekends))==len(weekends))
    require(type(holidays) is list and len(holidays)<=500)
    h=[date(x) for x in holidays];require(len(set(h))==len(h))
    return set(weekends),set(h)
def is_work(d,w,h):return d.weekday() not in w and d not in h
def business_days(a):
    fields(a,('start','end','weekend','holidays'))
    start,end=date(a['start']),date(a['end']);n=(end-start).days;require(0<=n<=3660)
    w,h=business_rules(a);rows=[];weekend=holiday=0
    for i in range(n+1):
        d=start+i*DAY
        if d.weekday() in w:weekend+=1
        elif d in h:holiday+=1
        else:rows.append(d.isoformat())
    return {'start':a['start'],'end':a['end'],'inclusive_calendar_days':n+1,'business_days':len(rows),'weekend_days':weekend,'holiday_nonweekend_days':holiday,'dates':rows}
def business_offset(a):
    fields(a,('start','offset','weekend','holidays'))
    d=date(a['start']);offset=integer(a['offset'],-3660,3660);w,h=business_rules(a)
    # Zero is identity even on a nonworking date. Nonzero excludes starting date.
    remain=abs(offset);step=DAY if offset>0 else -DAY;traversed=0
    while remain:
        d=checked_date(d+step);traversed+=1;require(traversed<=27000)
        if is_work(d,w,h):remain-=1
    return {'start':a['start'],'offset':offset,'date':d.isoformat(),'calendar_days_traversed':traversed,'result_is_business_day':is_work(d,w,h)}
def recurrence(a):
    fields(a,('start','through','frequency','interval','max_occurrences'))
    start,end=date(a['start']),date(a['through']);require(0<=(end-start).days<=3660)
    f=a['frequency'];require(type(f) is str and f in ('daily','weekly','monthly'))
    interval=integer(a['interval'],1,52);cap=integer(a['max_occurrences'],1,1000)
    out=[];skipped=0;i=0;truncated=False
    while True:
        if f in ('daily','weekly'):
            v=start+dt.timedelta(days=i*interval*(7 if f=='weekly' else 1))
            if v>end:break
        else:
            m=start.year*12+start.month-1+i*interval;y,mo=divmod(m,12);mo+=1
            if (y,mo)>(end.year,end.month):break
            if start.day>calendar.monthrange(y,mo)[1]:skipped+=1;i+=1;continue
            v=dt.date(y,mo,start.day)
            if v>end:break
        if len(out)==cap:truncated=True;break
        out.append(v.isoformat());i+=1
    return {'frequency':f,'interval':interval,'dates':out,'returned':len(out),'truncated':truncated,'skipped_missing_month_day':skipped,'scope':'Anchor-based inclusive recurrence; missing monthly day skipped, never clamped'}
def interval(v):
    require(type(v) is list and len(v)==2);a,b=(integer(x,0,1440) for x in v);require(a<b);return a,b
def free_windows(a):
    fields(a,('bounds','busy','minimum_minutes'))
    lo,hi=interval(a['bounds']);minimum=integer(a['minimum_minutes'],1,1440)
    require(type(a['busy']) is list and len(a['busy'])<=500)
    merged=[]
    for x,y in sorted(interval(v) for v in a['busy']):
        x=max(x,lo);y=min(y,hi)
        if x>=y:continue
        if merged and x<=merged[-1][1]:merged[-1][1]=max(merged[-1][1],y)
        else:merged.append([x,y])
    free=[];p=lo
    for x,y in merged:
        if p<x:free.append([p,x])
        p=y
    if p<hi:free.append([p,hi])
    return {'merged_busy':merged,'all_free':free,'qualifying_free':[i for i in free if i[1]-i[0]>=minimum],'free_minutes':sum(y-x for x,y in free),'busy_minutes':sum(y-x for x,y in merged),'scope':'One synthetic day, half-open minute intervals; no calendar access'}
def project_schedule(a):
    fields(a,('tasks',))
    tasks=a['tasks'];require(type(tasks) is list and 1<=len(tasks)<=100)
    by={}
    for task in tasks:
        fields(task,('id','duration','predecessors'));name=task['id'];require(type(name) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _-]{0,35}',name) is not None and name not in by)
        integer(task['duration'],1,365);prev=task['predecessors'];require(type(prev) is list and len(prev)<=100 and all(type(x) is str for x in prev) and len(set(prev))==len(prev) and name not in prev)
        by[name]=task
    require(all(set(t['predecessors'])<=set(by) for t in tasks))
    order=[];todo=set(by);starts={};finish={};parents={}
    while todo:
        ready=sorted(n for n in todo if all(p in finish for p in by[n]['predecessors']));require(bool(ready))
        for n in ready:
            pred=by[n]['predecessors'];parent=min(pred,key=lambda p:(-finish[p],p)) if pred else None
            starts[n]=finish[parent] if parent is not None else 0
            finish[n]=starts[n]+by[n]['duration'];parents[n]=parent
            order.append(n);todo.remove(n)
    total=max(finish.values());succ={n:[] for n in by}
    for n in by:
        for p in by[n]['predecessors']:succ[p].append(n)
    latest_start={};latest_finish={}
    for n in reversed(order):
        latest_finish[n]=min((latest_start[k] for k in succ[n]),default=total)
        latest_start[n]=latest_finish[n]-by[n]['duration']
    path=[];last=min((n for n in by if finish[n]==total))
    while last is not None:path.append(last);last=parents[last]
    rows=[{'id':n,'duration':by[n]['duration'],'earliest_start':starts[n],'earliest_finish':finish[n],'latest_start':latest_start[n],'latest_finish':latest_finish[n],'total_float':latest_start[n]-starts[n],'critical':starts[n]==latest_start[n]} for n in order]
    return {'project_duration':total,'tasks':rows,'critical_path':list(reversed(path)),'critical_tasks':[r['id'] for r in rows if r['critical']],'scope':'Precedence-only integer durations, start zero, unlimited resources; one deterministic critical-path witness'}
OPERATIONS={'calendar.timezone_convert':timezones,'calendar.business_days':business_days,'calendar.business_offset':business_offset,'calendar.recurrence_preview':recurrence,'calendar.free_windows':free_windows,'project.critical_path':project_schedule}
