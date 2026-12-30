"""Ordinary synthetic civil-time cases; no external calendars or real people."""
import datetime as dt,calendar,json,random,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from w82_calendar_entry import checked
from pocket_executor import Refused
r=random.Random(20261230);cases=[]
def add(name,args):
    out=checked('calendar.'+name,args)
    cases.append(dict(route='calendar.'+name,arguments=args,status='EXECUTED',result=out))
    return out
iso=dt.date.isoformat
for i in range(100):
    a=dt.date(2001,1,1)+dt.timedelta(days=r.randrange(365*26));b=a+dt.timedelta(days=r.randrange(1,170));day=iso(a);end=iso(b)
    weekdays=sorted(r.sample(range(1,8),r.randrange(1,8)));holiday=[iso(a+dt.timedelta(days=r.randrange((b-a).days)))]
    common=dict(start=day,end=end);work=dict(weekdays=weekdays,holidays=holiday)
    p=add('period',dict(day=day,fiscal_start_month=r.randrange(1,13)))
    assert (p['iso_year'],p['iso_week'])==tuple(a.isocalendar()[:2])
    el=add('elapsed',common);assert el['days']==(b-a).days
    bs=add('business_span',dict(common,**work))
    assert bs['workdays']==sum(1 for n in range((b-a).days) if (a+dt.timedelta(days=n)).isoweekday() in weekdays and iso(a+dt.timedelta(days=n)) not in holiday)
    offset=r.randrange(-12,13);due=add('due_date',dict(start=day,offset=offset,**work))
    assert due['elapsed_days']==(dt.date.fromisoformat(due['date'])-a).days
    mw=add('monthly_weekday',dict(common,weekday=r.randrange(1,8),ordinal=r.choice([-1,1,2,3,4,5])))
    assert len(mw['dates'])==mw['count'] and all(day<=x<end for x in mw['dates'])
    install=add('installments',dict(first=day,count=6,every_months=1,preserve_month_end=True,adjust='modified_following',**work))
    assert len(install['dates'])==6 and install['dates']==sorted(set(install['dates']))
    dc=add('day_count',common);assert dc['days']==(b-a).days
    grid=add('month_grid',dict(day=day,starts_on=r.randrange(1,8),notes=[dict(day=day,note='Review sample')]))
    assert grid['days']==calendar.monthrange(a.year,a.month)[1] and len(grid['rows'])==grid['weeks']+1
    proj=add('project',dict(tasks=[dict(label='Draft',start=day,end=end,progress=.25),dict(label='Review',start=iso(a+dt.timedelta(days=1)),end=iso(b+dt.timedelta(days=2)),progress=.5)],as_of=day))
    assert proj['duration']==(b-a).days+2
for i in range(30):
    a=dt.date(2027,1,1)+dt.timedelta(days=r.randrange(365));day=iso(a);stamp=day+'T12:00Z'
    add('zone_times',dict(utc=stamp,zones=['UTC','America/Chicago','Europe/London','Asia/Tokyo']))
    add('resolve_local',dict(day=day,time='12:00',zone='America/Chicago'))
    add('meeting_options',dict(first_day=day,days=1,duration_minutes=30,people=[dict(name='Team_A',zone='UTC',weekdays=[1,2,3,4,5,6,7],start='09:00',end='17:00'),dict(name='Team_B',zone='Europe/London',weekdays=[1,2,3,4,5,6,7],start='09:00',end='17:00')],limit=3,require_match=True))
    ts=add('timesheet',dict(shifts=[dict(day=day,start='08:00',end='12:00',break_minutes=15),dict(day=day,start='13:00',end='16:00',break_minutes=15)],weekly_limit_minutes=300));assert ts['paid_minutes']==390 and ts['regular_minutes']==300 and ts['overtime_minutes']==90
    win=add('free_windows',dict(start=day+'T08:00Z',end=day+'T12:00Z',busy=[dict(start=day+'T09:00Z',end=day+'T10:00Z')],buffer_minutes=15,minimum_minutes=15));assert win['available_minutes']==150 and win['longest_minutes']==105
# Fixed known offset transition checks (US Central, not an event).
for day,time,status,utc in [('2027-03-14','02:30','gap',[]),('2027-11-07','01:30','ambiguous',['2027-11-07T06:30Z','2027-11-07T07:30Z'])]:
    out=add('resolve_local',dict(day=day,time=time,zone='America/Chicago'));assert out['status']==status and out['utc']==utc
Path(sys.argv[1]).write_text(json.dumps(cases,ensure_ascii=False,allow_nan=False))
print('Independent reference cases:',len(cases))
