"""Independent parser, calendar artifact tests; no calendar API, invitations or people."""
from astral_ical_web_ops import OPERATIONS
import base64,hashlib,datetime as dt,json,random,re,sys
rng=random.Random(620);cases=[]
def add(route,a,check=None):
 status='EXECUTED' if check else 'REFUSED'
 try:r=OPERATIONS[route](a)
 except (ValueError,TypeError,KeyError,OverflowError):r=None
 assert (r is not None)==bool(check),(route,a,r)
 if r is not None:
  raw=base64.b64decode(r['file']['base64'],validate=True);assert r['sha256']==hashlib.sha256(raw).hexdigest() and r['bytes']==len(raw)
  check(r,raw)
 cases.append({'route':route,'arguments':a,'status':status,'result':r})
def parse(raw,kind):
 assert raw.endswith(b'\r\n');physical=raw[:-2].split(b'\r\n')
 assert all(len(x)<=75 for x in physical)
 logical=[]
 for line in physical:
  s=line.decode('utf-8')
  if s.startswith(' '):assert logical;logical[-1]+=s[1:]
  else:logical.append(s)
 assert logical[:4]==['BEGIN:VCALENDAR','PRODID:-//Pocket//Calendar 1.0//EN','VERSION:2.0','CALSCALE:GREGORIAN'] and logical[-1]=='END:VCALENDAR'
 entries=[];record=None
 for line in logical[4:-1]:
  if line=='BEGIN:'+kind:assert record is None;record={}
  elif line=='END:'+kind:assert record is not None;entries.append(record);record=None
  else:
   assert record is not None;k,v=line.split(':',1);assert k not in record;record[k]=v
 assert record is None
 ids=[r['UID'] for r in entries];assert len(ids)==len(set(ids)) and all(re.fullmatch('[0-9a-f]{32}@pocket.invalid',x) for x in ids)
 return entries
def unescape(s):
 return re.sub(r'\\([nN,;\\])',lambda m:'\n' if m[1].lower()=='n' else m[1],s)
def ut(s):return s.replace('-','').replace(':','')
def norm(s):return s.replace('\r\n','\n').replace('\r','\n').strip()
def check_events(r,raw,rows,stamp):
 es=parse(raw,'VEVENT');assert r['file']['name']=='events.ics' and r['file']['mime']=='text/calendar' and r['events']==len(es)==len(rows)
 seconds=0
 for e,row in zip(es,rows):
  assert set(e)==({'UID','DTSTAMP','SUMMARY','DTSTART','DTEND','LOCATION'} if len(row)==4 else {'UID','DTSTAMP','SUMMARY','DTSTART','DTEND'})
  assert e['DTSTAMP']==ut(stamp) and unescape(e['SUMMARY'])==norm(row[0]) and e['DTSTART']==ut(row[1]) and e['DTEND']==ut(row[2])
  if len(row)==4:assert unescape(e['LOCATION'])==norm(row[3])
  seconds+=(dt.datetime.fromisoformat(row[2][:-1])-dt.datetime.fromisoformat(row[1][:-1])).total_seconds()
 assert r['totalMinutes']==seconds/60
def check_tasks(r,raw,rows,stamp):
 es=parse(raw,'VTODO');assert r['file']['name']=='tasks.ics' and r['file']['mime']=='text/calendar' and r['tasks']==len(es)==len(rows)
 for e,row in zip(es,rows):
  assert set(e)=={'UID','DTSTAMP','SUMMARY','DUE;VALUE=DATE','PRIORITY','STATUS'}
  assert e['DTSTAMP']==ut(stamp) and unescape(e['SUMMARY'])==norm(row[0]) and e['DUE;VALUE=DATE']==row[1].replace('-','') and e['PRIORITY']==str(row[2]) and e['STATUS']==('COMPLETED' if row[3] else 'NEEDS-ACTION')
 assert r['pending']==sum(not x[3] for x in rows)
samples=['Project plan','Review; summary, literal','Café 🙂 '*10,'Line one\r\nATTENDEE:literal not a property','Escaped \\ value','字'*55]
def iso(t):return t.isoformat(timespec='seconds')+'Z'
for i in range(200):
 base=dt.datetime(2024,2,28,23,45)+dt.timedelta(days=rng.randint(0,1000),seconds=rng.randint(0,3600));stamp=iso(dt.datetime(2000,1,1)+dt.timedelta(seconds=i));rows=[]
 for j in range(rng.randint(1,5)):
  start=base+dt.timedelta(seconds=rng.randint(0,5000));end=start+dt.timedelta(seconds=rng.randint(1,100000));row=[rng.choice(samples),iso(start),iso(end)]
  if j%2:row.append('Room; '+str(j))
  rows.append(row)
 add('doc.ics_events',{'events':rows,'stamp':stamp},lambda r,raw:check_events(r,raw,rows,stamp))
 tasks=[[rng.choice(samples),(base.date()+dt.timedelta(days=j)).isoformat(),rng.randint(1,9),bool(j%2)] for j in range(rng.randint(1,5))]
 add('doc.ics_tasks',{'tasks':tasks,'stamp':stamp},lambda r,raw:check_tasks(r,raw,tasks,stamp))
stamp='2000-01-01T00:00:00Z'
rows=[['Duplicate','0001-01-01T00:00:00Z','0001-01-01T00:00:01Z']]*2
add('doc.ics_events',{'events':rows,'stamp':stamp},lambda r,raw:check_events(r,raw,rows,stamp))
tasks=[['Task '+str(i),'9999-12-31',1,False] for i in range(128)]
add('doc.ics_tasks',{'tasks':tasks,'stamp':stamp},lambda r,raw:check_tasks(r,raw,tasks,stamp))
for route,a in [
 ('doc.ics_events',{'events':[['x','2026-02-29T12:00:00Z','2026-03-01T12:00:00Z']],'stamp':stamp}),
 ('doc.ics_events',{'events':[['x','2024-02-29T24:00:00Z','2024-03-01T12:00:00Z']],'stamp':stamp}),
 ('doc.ics_events',{'events':[['x','2024-02-29T12:00:00Z','2024-02-29T12:00:00Z']],'stamp':stamp}),
 ('doc.ics_events',{'events':[['x','2024-02-29T12:00:00+00:00','2024-02-29T13:00:00Z']],'stamp':stamp}),
 ('doc.ics_events',{'events':[['x','2024-02-29T12:00:00Z','2024-02-29T13:00:00Z','\x00']],'stamp':stamp}),
 ('doc.ics_events',{'events':[],'stamp':stamp}),
 ('doc.ics_events',{'events':[['x','2024-02-29T12:00:00Z','2024-02-29T13:00:00Z']]*129,'stamp':stamp}),
 ('doc.ics_tasks',{'tasks':[['x','20240229',1,False]],'stamp':stamp}),
 ('doc.ics_tasks',{'tasks':[['x','2023-02-29',1,False]],'stamp':stamp}),
 ('doc.ics_tasks',{'tasks':[['x','2024-02-29',0,False]],'stamp':stamp}),
 ('doc.ics_tasks',{'tasks':[['x','2024-02-29',1,1]],'stamp':stamp}),
 ('doc.ics_tasks',{'tasks':[['x','2024-02-29',True,False]],'stamp':stamp}),
 ('doc.ics_tasks',{'tasks':[['x','2024-02-29',1,False]],'stamp':'2024-01-01'}),
 ('doc.ics_tasks',{'tasks':[['x','2024-02-29',1,False]],'stamp':stamp,'extra':'x'})
 ]+[(r,{}) for r in OPERATIONS]:add(route,a)
if '--standalone' not in sys.argv:
 from pocket_executor import Executor
 e=Executor(http=lambda *a,**k:(_ for _ in ()).throw(AssertionError('network blocked')))
 for c in cases:
  r=e.run(c['route'],c['arguments'],'execute');assert r['status']==c['status'],(c,r)
  if c['status']=='EXECUTED':assert r['result']==c['result'],(c,r)
if len(sys.argv)>1 and not sys.argv[1].startswith('--'):open(sys.argv[1],'w').write(json.dumps(cases,ensure_ascii=False))
print(json.dumps({'cases':len(cases),'positive':sum(c['status']=='EXECUTED' for c in cases),'refused':sum(c['status']=='REFUSED' for c in cases)}))
