"""Gregorian civil dates, business calendars and auditable time arithmetic.

Date strings are ISO Gregorian calendar dates. No route reads the current clock.
Half-open intervals include the start and exclude the end unless specified.
"""
from datetime import date, timedelta, datetime, timezone
from calendar import monthrange
import re
from .core import route, need, text, arr, integer, obj, choice, num, B, S, T

DATE=text(10,10)
CLOCK=text(5,5)
WEEKDAYS=arr(integer(1,7),7)
HOLIDAYS=arr(DATE,240,0)
WEEK=[1,2,3,4,5]
DAY=timedelta(days=1)
WEEK_NAMES=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
BASE=dict(weekdays=WEEKDAYS,holidays=HOLIDAYS)
SAMPLE=dict(weekdays=WEEK,holidays=['2028-02-29'])


def parse(s):
    need(re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',s),'Expected a calendar date YYYY-MM-DD')
    d=date.fromisoformat(s)
    need(1900<=d.year<=2199,'Use dates in 1900–2199')
    return d


def delta(start,end,limit=36525):
    a=parse(start);b=parse(end);n=(b-a).days
    need(0<=n<=limit,'Select an increasing date range within the supported horizon')
    return a,b,n


def month_end(d):
    return d.replace(day=monthrange(d.year,d.month)[1])


def shift(d,n,preserve=False):
    year,month0=divmod(d.year*12+d.month-1+n,12)
    last=monthrange(year,month0+1)[1]
    return date(year,month0+1,last if preserve and d==month_end(d) else min(d.day,last))


def work(weekdays,holidays):
    need(len(set(weekdays))==len(weekdays),'Choose each ISO weekday only once')
    days={parse(s) for s in holidays}
    need(len(days)==len(holidays),'Repeated holiday')
    return lambda d:d.isoweekday() in weekdays and d not in days


def time_of_day(s):
    need(re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',s),'Expected HH:MM, 00:00 through 23:59')
    return int(s[:2])*60+int(s[3:])


@route('calendar.period','Locate a date in its ISO week and fiscal quarter, naming the fiscal year by its ending calendar year.',
       dict(day=DATE,fiscal_start_month=integer(1,12)),
       'weekday:s iso_week:i iso_year:i day_of_year:i fiscal_year:i fiscal_quarter:i quarter_start:s quarter_end:s',
       dict(day='2021-01-01',fiscal_start_month=7),
       dict(weekday='Friday',iso_year=2020,iso_week=53,fiscal_year=2021,fiscal_quarter=3,quarter_end='2021-03-31'))
def period(day,fiscal_start_month):
    d=parse(day)
    fiscal=date(d.year-int(d.month<fiscal_start_month),fiscal_start_month,1)
    quarter=(d.month-fiscal_start_month)%12//3+1
    q=shift(fiscal,(quarter-1)*3)
    return dict(weekday=WEEK_NAMES[d.weekday()],iso_week=d.isocalendar().week,iso_year=d.isocalendar().year,
                day_of_year=d.timetuple().tm_yday,fiscal_year=(shift(fiscal,12)-DAY).year,fiscal_quarter=quarter,
                quarter_start=q.isoformat(),quarter_end=(shift(q,3)-DAY).isoformat())


@route('calendar.elapsed','Decompose elapsed calendar time into complete years, months and remaining days using clamped start-day anniversaries.',
       dict(start=DATE,end=DATE),'days:i years:i months:i remaining_days:i last_anniversary:s',
       dict(start='2024-02-29',end='2025-03-03'),dict(days=368,years=1,months=0,remaining_days=3,last_anniversary='2025-02-28'))
def elapsed(start,end):
    a,b,n=delta(start,end,110000)
    m=(b.year-a.year)*12+b.month-a.month
    if shift(a,m)>b:m-=1
    last=shift(a,m)
    return dict(days=n,years=m//12,months=m%12,remaining_days=(b-last).days,last_anniversary=last.isoformat())


@route('calendar.business_span','Count working days in a half-open date range with a custom ISO workweek, excluding only active-day holidays.',
       dict(start=DATE,end=DATE,**BASE),'workdays:i calendar_days:i rest_days:i holidays:ss',
       dict(start='2028-02-28',end='2028-03-06',**SAMPLE),dict(workdays=4,calendar_days=7,rest_days=2,holidays=['2028-02-29']))
def span(start,end,weekdays,holidays):
    a,b,n=delta(start,end)
    work(weekdays,holidays)
    count=n//7*len(weekdays)+sum((a+timedelta(days=i)).isoweekday() in weekdays for i in range(n%7))
    excluded=sorted(s for s in holidays if a<=parse(s)<b and parse(s).isoweekday() in weekdays)
    return dict(workdays=count-len(excluded),calendar_days=n,rest_days=n-count,holidays=excluded)


@route('calendar.due_date','Move by signed business days excluding the start. A zero offset preserves the original date.',
       dict(start=DATE,offset=integer(-3000,3000),**BASE),'date:s weekday:s elapsed_days:i skipped:i',
       dict(start='2028-02-25',offset=2,**SAMPLE),dict(date='2028-03-01',weekday='Wednesday',skipped=3))
def due(start,offset,weekdays,holidays):
    active=work(weekdays,holidays)
    d=parse(start);sign=1 if offset>=0 else -1;pending=abs(offset);n=0
    while pending:
        d+=sign*DAY;n+=1
        need(1900<=d.year<=2199 and n<=23000,'Target date outside the supported horizon')
        if active(d):pending-=1
    return dict(date=d.isoformat(),weekday=WEEK_NAMES[d.weekday()],elapsed_days=n*sign,skipped=n-abs(offset))


@route('calendar.monthly_weekday','Expand a monthly ordinal weekday rule, skipping nonexistent fifth weekdays. Ordinal -1 means the last occurrence.',
       dict(start=DATE,end=DATE,weekday=integer(1,7),ordinal=integer(-1,5)),'dates:ss count:i missing_months:ss',
       dict(start='2024-01-01',end='2024-04-01',weekday=1,ordinal=5),
       dict(dates=['2024-01-29'],count=1,missing_months=['2024-02','2024-03']))
def monthly(start,end,weekday,ordinal):
    a,b,n=delta(start,end,7305)
    need(ordinal!=0,'Choose 1 through 5 or -1')
    d=a.replace(day=1);dates=[];missing=[]
    while d<b:
        last=month_end(d)
        x=last-timedelta(days=(last.isoweekday()-weekday)%7) if ordinal==-1 else d+timedelta(days=(weekday-d.isoweekday())%7+(ordinal-1)*7)
        if x.month!=d.month:missing.append(d.isoformat()[:7])
        elif a<=x<b:dates.append(x.isoformat())
        d=shift(d,1)
    return dict(dates=dates,count=len(dates),missing_months=missing)


@route('calendar.installments','Generate anchor-based monthly installment dates and apply following, preceding or modified-following business-day adjustments.',
       dict(first=DATE,count=integer(1,240),every_months=integer(1,12),preserve_month_end=B,
            adjust=choice('following','preceding','modified_following'),**BASE),
       'dates:ss unadjusted:ss changes:i',
       dict(first='2024-01-31',count=3,every_months=1,preserve_month_end=True,adjust='modified_following',weekdays=WEEK,holidays=[]),
       dict(dates=['2024-01-31','2024-02-29','2024-03-29'],changes=1))
def installments(first,count,every_months,preserve_month_end,adjust,weekdays,holidays):
    anchor=parse(first);active=work(weekdays,holidays)
    dates=[];base=[]
    for i in range(count):
        d=shift(anchor,i*every_months,preserve_month_end)
        base.append(d.isoformat())
        x=d
        if adjust!='preceding':
            while not active(x):x+=DAY
        if adjust=='preceding' or adjust=='modified_following' and x.month!=d.month:
            x=d
            while not active(x):x-=DAY
        need(1900<=x.year<=2199 and (not dates or dates[-1]<x.isoformat()),'Adjusted dates overlap or exceed supported range')
        dates.append(x.isoformat())
    return dict(dates=dates,unadjusted=base,changes=sum(a!=b for a,b in zip(dates,base)))


@route('calendar.day_count','Compare Actual/360, Actual/365 Fixed, Actual/Actual ISDA and 30E/360 year fractions for a period.',
       dict(start=DATE,end=DATE),'days:i act_360:n act_365:n act_act_isda:n thirty_e_360:n',
       dict(start='2024-01-01',end='2025-01-01'),dict(days=366,act_act_isda=1,thirty_e_360=1,act_365=366/365))
def day_count(start,end):
    a,b,n=delta(start,end,110000)
    amount=0;current=a
    while current<b:
        y=current.year
        stop=date(y+1,1,1)
        amount+=(min(b,stop)-current).days/(stop-date(y,1,1)).days
        current=stop
    d360=(b.year-a.year)*360+30*(b.month-a.month)+min(30,b.day)-min(30,a.day)
    return dict(days=n,act_360=n/360,act_365=n/365,act_act_isda=amount,thirty_e_360=d360/360)


@route('calendar.month_grid','Build a printable month matrix with selectable first weekday, special-date annotations and blank cells outside the month.',
       dict(day=DATE,starts_on=integer(1,7),notes=arr(obj(day=DATE,note=text(100)),60,0)),
       'month:s rows:a weeks:i days:i',
       dict(day='2024-02-15',starts_on=1,notes=[dict(day='2024-02-29',note='Field trip')]),
       dict(weeks=5,days=29,month='2024-02'))
def month_grid(day,starts_on,notes):
    d=parse(day).replace(day=1)
    length=month_end(d).day
    headers=[WEEK_NAMES[(starts_on+i-1)%7] for i in range(7)]
    pad=(d.isoweekday()-starts_on)%7
    cells=['']*pad+[str(i+1) for i in range(length)]
    for r in notes:
        when=parse(r['day'])
        need(when.replace(day=1)==d,'A note belongs to a different month')
        cells[pad+when.day-1]+='\n'+r['note']
    cells+=['']*((-len(cells))%7)
    return dict(month=day[:7],rows=[headers]+[cells[i:i+7] for i in range(0,len(cells),7)],weeks=len(cells)//7,days=length)


@route('calendar.timesheet','Total local clock shifts including overnight spans, rest breaks and ISO-week overtime assigned by shift start. Reject overlaps and ambiguous equal start and end times.',
       dict(shifts=arr(obj(day=DATE,start=CLOCK,end=CLOCK,break_minutes=integer(0,1439)),240),weekly_limit_minutes=integer(1,10080)),
       'paid_minutes:i regular_minutes:i overtime_minutes:i weeks:os rows:a',
       dict(shifts=[dict(day='2026-04-06',start='21:00',end='02:00',break_minutes=30),dict(day='2026-04-07',start='10:00',end='18:00',break_minutes=60)],weekly_limit_minutes=600),
       dict(paid_minutes=690,regular_minutes=600,overtime_minutes=90))
def timesheet(shifts,weekly_limit_minutes):
    last=-1;rows=[['Shift starts','Paid minutes','Regular','Overtime']];groups={}
    for r in sorted(shifts,key=lambda s:(s['day'],s['start'])):
        d=parse(r['day']);a=time_of_day(r['start']);b=time_of_day(r['end'])
        need(a!=b,'Use distinct shift start and end times')
        stamp=d.toordinal()*1440+a
        need(stamp>=last,'Shifts overlap')
        duration=(b-a)%1440
        last=stamp+duration
        paid=duration-r['break_minutes']
        need(paid>0,'Break must be shorter than the shift')
        label=(d-timedelta(days=d.weekday())).isoformat()
        acc=groups.setdefault(label,dict(week_start=label,regular=0,overtime=0))
        base=min(paid,max(0,weekly_limit_minutes-acc['regular']))
        acc['regular']+=base;acc['overtime']+=paid-base
        rows.append([r['day']+' '+r['start'],paid,base,paid-base])
    regular=sum(v['regular'] for v in groups.values());extra=sum(v['overtime'] for v in groups.values())
    return dict(paid_minutes=regular+extra,regular_minutes=regular,overtime_minutes=extra,weeks=list(groups.values()),rows=rows)


@route('calendar.project','Convert dated tasks with exclusive end dates into a relative project timeline and a labeled spreadsheet.',
       dict(tasks=arr(obj(label=text(32),start=DATE,end=DATE,progress=num(0,1)),40),as_of=DATE),
       'tasks:os today:i rows:a start:s end:s duration:i',
       dict(tasks=[dict(label='Review',start='2027-05-12',end='2027-05-15',progress=.5)],as_of='2027-05-13'),
       dict(duration=3,today=1,tasks=[dict(label='Review',start=0,end=3,progress=.5)]))
def project(tasks,as_of):
    first=min(parse(x['start']) for x in tasks);last=max(parse(x['end']) for x in tasks)
    day=parse(as_of)
    need(day>=first,'Use an as-of day on or after the project starts')
    out=[];sheet=[['Task','Start','End (exclusive)','Duration in days','Percent complete']]
    for r in tasks:
        a,b,n=delta(r['start'],r['end'])
        need(n>0,'Use a positive duration')
        out.append(dict(label=r['label'],start=(a-first).days,end=(b-first).days,progress=r['progress']))
        sheet.append([r['label'],r['start'],r['end'],n,r['progress']*100])
    return dict(tasks=out,today=(day-first).days,rows=sheet,start=first.isoformat(),end=last.isoformat(),duration=(last-first).days)
