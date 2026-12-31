import json,sys,hashlib
from pathlib import Path
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo,TZPATH
from aggregate import aggregate,Refusal
z=ZoneInfo('America/Chicago')
zonepath=next(Path(p)/'America/Chicago' for p in TZPATH if (Path(p)/'America/Chicago').is_file())
tzdb=zonepath.parent.parent/'tzdata.zi';version=tzdb.read_text().splitlines()[0] if tzdb.exists() else 'unverified'
def fmt(t):return t.isoformat(timespec='seconds').replace('+00:00','Z')
def request(start,end):
 s=datetime.fromisoformat(start);e=datetime.fromisoformat(end)
 n=int((e-s).total_seconds()/3600)
 return dict(start=start,end=end,source_seconds=3600,target_seconds=3600,null_policy='skip',missing_policy='reject',observations=[dict(timestamp=fmt(s+timedelta(hours=i)),value=1) for i in range(n)])
cases=[]
for id,d1,d2,s,e,n in [
 ('spring-short-day','2024-03-10','2024-03-11','2024-03-10T06:00:00Z','2024-03-11T05:00:00Z',23),
 ('fall-long-day','2024-11-03','2024-11-04','2024-11-03T05:00:00Z','2024-11-04T06:00:00Z',25)]:
 a=datetime.fromisoformat(d1).replace(tzinfo=z).astimezone(timezone.utc);b=datetime.fromisoformat(d2).replace(tzinfo=z).astimezone(timezone.utc)
 assert (fmt(a),fmt(b))==(s,e)
 q=request(s,e);r=aggregate(q)
 actual=dict(count=r['summary']['count'],sum=r['summary']['output_sum'],bins=len(r['bins']))
 exp=dict(count=n,sum=str(n),bins=n)
 cases.append(dict(id=id,wall=[d1,d2],utc=[s,e],expected=exp,actual=actual,pass_=actual==exp))
q=request('2024-11-03T05:00:00Z','2024-11-04T06:00:00Z')
q['observations'][0]['timestamp']='2024-11-03T00:00:00-05:00'
try:aggregate(q);a='accepted'
except Refusal as e:a=str(e)
cases.append(dict(id='explicit-offset-not-accepted-by-UTC-only-target',expected='timestamp_requires_utc_seconds',actual=a,pass_=a=='timestamp_requires_utc_seconds'))
# 24-hour fixed assumption differs for both DST days; UTC target itself does not resolve wall times.
assert 23!=24 and 25!=24
print(json.dumps(dict(target_commit='f44ed285a3891901976425f19b467076911320b4',target_sha256=hashlib.sha256(Path('aggregate.py').read_bytes()).hexdigest(),iana_header=version,zone_sha256=hashlib.sha256(zonepath.read_bytes()).hexdigest(),python=sys.version,scope='externally resolved UTC boundaries; target has no timezone resolver',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
