"""Explicit time zones and passive iCalendar files. No attendee, alarm or delivery support."""
from datetime import datetime, timedelta, timezone
import re
from .calendar_tools import parse, time_of_day, DATE, CLOCK, WEEKDAYS
from .core import route, need, text, arr, obj, integer, B
from pocket_executor import Refused

UTC=timezone.utc
STAMP=text(17,17)
ZONE=text(64)
PARTICIPANT=obj(name=text(36),zone=ZONE,weekdays=WEEKDAYS,start=CLOCK,end=CLOCK)
ATTENDEES=[
    dict(name='Seattle',zone='America/Los_Angeles',weekdays=[1,2,3,4,5],start='08:00',end='17:00'),
    dict(name='London',zone='Europe/London',weekdays=[1,2,3,4,5],start='09:00',end='18:00')]
EVENT=obj(uid=text(100),summary=text(200),start=STAMP,end=STAMP,**{'location?':text(200,0),'description?':text(2000,0)})
DEMO_EVENT=dict(uid='planning-2026-05-07@local.invalid',summary='Project check-in',start='2026-05-07T15:00Z',end='2026-05-07T15:30Z',
                location='Studio 2',description='Review scope, dates and next steps.')
CREATED='2026-05-01T10:00Z'


def instant(s):
    need(len(s)==17 and s[10]=='T' and s[16]=='Z','Use UTC timestamps YYYY-MM-DDTHH:MMZ')
    d=parse(s[:10])
    return datetime(d.year,d.month,d.day,tzinfo=UTC)+timedelta(minutes=time_of_day(s[11:16]))


def stamp(t):
    return t.astimezone(UTC).strftime('%Y-%m-%dT%H:%MZ')


def zone_obj(name):
    if name=='UTC':return UTC
    need(re.fullmatch(r'[A-Za-z]+(?:/[A-Za-z0-9_+-]+){1,3}',name),'Use UTC or an IANA place name, such as Europe/Paris')
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except (ImportError,KeyError,ValueError,OSError):
        raise Refused('Time zone unavailable in this host. Check the IANA name or use UTC') from None


def local(t,z):
    d=t.astimezone(z)
    return dict(day=d.date().isoformat(),time=d.strftime('%H:%M'),weekday=d.isoweekday(),
                offset_minutes=int(d.utcoffset().total_seconds()//60))


def safe_time(t):
    need(2000<=t.year<=2037,'Use 2000 through 2037 for zone conversion')


@route('calendar.zone_times','Convert a UTC instant to local clock readings and ISO weekdays using the host time-zone database. Supports UTC and IANA zones, 2000–2037.',
       dict(utc=STAMP,zones=arr(ZONE,24)),'places:os count:i',
       dict(utc='2027-01-15T14:00Z',zones=['UTC']),
       dict(count=1,places=[dict(day='2027-01-15',time='14:00',weekday=5,offset_minutes=0)]))
def zone_times(utc,zones):
    t=instant(utc);safe_time(t)
    need(len(set(zones))==len(zones),'Choose distinct zones')
    return dict(places=[dict(zone=k,**local(t,zone_obj(k))) for k in zones],count=len(zones))


@route('calendar.resolve_local','Find every UTC instant for a local wall time, distinguishing gaps and repeated times at daylight-saving transitions.',
       dict(day=DATE,time=CLOCK,zone=ZONE),'status:s utc:ss offsets:is',
       dict(day='2027-01-15',time='07:45',zone='UTC'),dict(status='unique',utc=['2027-01-15T07:45Z'],offsets=[0]))
def resolve_local(day,time,zone):
    wall=instant(day+'T'+time+'Z').replace(tzinfo=None);safe_time(wall)
    z=zone_obj(zone)
    found={}
    for fold in (0,1):
        t=wall.replace(tzinfo=z,fold=fold).astimezone(UTC)
        if t.astimezone(z).replace(tzinfo=None)==wall:
            found[stamp(t)]=local(t,z)['offset_minutes']
    stamps=sorted(found)
    return dict(status=['gap','unique','ambiguous'][len(stamps)],utc=stamps,offsets=[found[k] for k in stamps])


@route('calendar.meeting_options','Rank 15-minute UTC grid slots within every participant’s local weekday and office hours. Reject meetings crossing an offset change.',
       dict(first_day=DATE,days=integer(1,7),duration_minutes=integer(1,600),people=arr(PARTICIPANT,10,2),limit=integer(1,30),**{'require_match?':B}),
       'slots:os available:i candidates:i',
       dict(first_day='2026-05-07',days=1,duration_minutes=30,
            people=[dict(p,zone='UTC') for p in ATTENDEES],limit=2),dict(available=31,candidates=96))
def meetings(first_day,days,duration_minutes,people,limit,require_match=False):
    start=instant(first_day+'T00:00Z');safe_time(start+timedelta(days=days))
    need(len({p['name'] for p in people})==len(people),'Use distinct participant names')
    roster=[]
    for p in people:
        lo=time_of_day(p['start']);hi=time_of_day(p['end'])
        need(hi>lo and len(set(p['weekdays']))==len(p['weekdays']),'Use increasing same-day hours and distinct weekdays')
        roster.append((p,zone_obj(p['zone']),lo,hi))
    slots=[]
    for i in range(days*96):
        a=start+timedelta(minutes=i*15);b=a+timedelta(minutes=duration_minutes)
        places=[];deviations=[]
        for p,z,lo,hi in roster:
            v=local(a,z);m=time_of_day(v['time'])
            if v['weekday'] not in p['weekdays'] or m<lo or m+duration_minutes>hi:break
            end=local(b,z)
            if end['offset_minutes']!=v['offset_minutes'] or v['day']!=end['day']:break
            deviations.append(abs(m*2+duration_minutes-lo-hi))
            places.append(dict(name=p['name'],day=v['day'],start=v['time'],end=end['time'],zone=p['zone']))
        else:
            slots.append(dict(start=stamp(a),end=stamp(b),local=places,
                              worst_midpoint_minutes=max(deviations)/2,total_midpoint_minutes=sum(deviations)/2))
    need(slots or not require_match,'No shared time found. Widen office hours, try a shorter meeting or change the first day')
    slots.sort(key=lambda r:(r['worst_midpoint_minutes'],r['total_midpoint_minutes'],r['start']))
    return dict(slots=slots[:limit],available=len(slots),candidates=days*96)


@route('calendar.free_windows','Intersect a UTC planning horizon with busy intervals and minimum turnaround buffers to return free meeting windows.',
       dict(start=STAMP,end=STAMP,busy=arr(obj(start=STAMP,end=STAMP),240,0),buffer_minutes=integer(0,1440),minimum_minutes=integer(1,10080)),
       'windows:os available_minutes:i longest_minutes:i',
       dict(start='2026-05-07T08:00Z',end='2026-05-07T18:00Z',busy=[dict(start='2026-05-07T10:00Z',end='2026-05-07T11:00Z')],
            buffer_minutes=15,minimum_minutes=60),dict(available_minutes=510,longest_minutes=405))
def windows(start,end,busy,buffer_minutes,minimum_minutes):
    a=instant(start);b=instant(end)
    need(a<b and b-a<=timedelta(days=366),'Use a positive horizon up to 366 days')
    pad=timedelta(minutes=buffer_minutes);cursor=a;out=[]
    spans=[]
    for r in busy:
        x=instant(r['start']);y=instant(r['end'])
        need(y>x,'Busy slots must have positive duration')
        spans.append((x-pad,y+pad))
    for x,y in sorted(spans)+[(b,b)]:
        stop=min(x,b)
        secs=int((stop-cursor).total_seconds()//60)
        if secs>=minimum_minutes:out.append(dict(start=stamp(cursor),end=stamp(stop),minutes=secs))
        cursor=max(cursor,y)
    return dict(windows=out,available_minutes=sum(r['minutes'] for r in out),longest_minutes=max([r['minutes'] for r in out]+[0]))

