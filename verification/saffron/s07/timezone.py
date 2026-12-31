from datetime import datetime,timezone,timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import hashlib,json,platform
root=Path('/usr/share/zoneinfo')
version=(root/'tzdata.zi').read_text().splitlines()[0]
assert version.startswith('# version '), 'IANA release must be identifiable'
names=['America/Chicago','Europe/Berlin','Australia/Lord_Howe','Pacific/Apia']
zones={}; hashes={}
for name in names:
    with (root/name).open('rb') as f: zones[name]=ZoneInfo.from_file(f,key=name)
    hashes[name]=hashlib.sha256((root/name).read_bytes()).hexdigest()
def candidates(name,wall):
    t=datetime.fromisoformat(wall); assert t.tzinfo is None
    out=set()
    for fold in (0,1):
        utc=t.replace(tzinfo=zones[name],fold=fold).astimezone(timezone.utc)
        if utc.astimezone(zones[name]).replace(tzinfo=None)==t:out.add(utc.isoformat())
    return sorted(out)
cases=[]
for i,(z,wall,expected) in enumerate([
 ('America/Chicago','2024-03-10T02:30:00',[]),
 ('America/Chicago','2024-11-03T01:30:00',['2024-11-03T06:30:00+00:00','2024-11-03T07:30:00+00:00']),
 ('America/Chicago','2024-03-10T03:00:00',['2024-03-10T08:00:00+00:00']),
 ('Europe/Berlin','2024-03-31T02:30:00',[]),
 ('Europe/Berlin','2024-10-27T02:30:00',['2024-10-27T00:30:00+00:00','2024-10-27T01:30:00+00:00']),
 ('Australia/Lord_Howe','2024-10-06T02:15:00',[]),
 ('Australia/Lord_Howe','2024-04-07T01:45:00',['2024-04-06T14:45:00+00:00','2024-04-06T15:15:00+00:00']),
 ('Pacific/Apia','2011-12-30T12:00:00',[]),
 ('Pacific/Apia','2011-12-31T00:00:00',['2011-12-30T10:00:00+00:00'])
]):
    actual=candidates(z,wall)
    cases.append(dict(caseId=f'S07-wall-{i}',zone=z,wall=wall,expected=expected,actual=actual,policy='reject gap; explicit disambiguation required for fold; unique accepted',result='PASS' if actual==expected else 'FAIL'))
for i,(z,day,expected) in enumerate([('America/Chicago','2024-03-10',23),('America/Chicago','2024-11-03',25),('Europe/Berlin','2024-03-31',23),('Europe/Berlin','2024-10-27',25),('Australia/Lord_Howe','2024-10-06',23.5),('Australia/Lord_Howe','2024-04-07',24.5)]):
    t=datetime.fromisoformat(day);s=candidates(z,t.isoformat());e=candidates(z,(t+timedelta(days=1)).isoformat());assert len(s)==len(e)==1
    actual=(datetime.fromisoformat(e[0])-datetime.fromisoformat(s[0])).total_seconds()/3600
    cases.append(dict(caseId=f'S07-day-{i}',zone=z,day=day,expectedHours=expected,actualHours=actual,result='PASS' if actual==expected else 'FAIL'))
# Attaching a zone alone erroneously yields a UTC instant for a nonexistent wall time.
naive=datetime(2024,3,10,2,30).replace(tzinfo=zones['America/Chicago']).astimezone(timezone.utc).isoformat()
assert naive and not candidates('America/Chicago','2024-03-10T02:30:00')
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',scope='standalone local IANA reference, no Pocket route invoked',python=platform.python_version(),ianaVersion=version,zoneFileSHA256=hashes,passCount=sum(c['result']=='PASS' for c in cases),failCount=sum(c['result']=='FAIL' for c in cases),naiveGapNegativeControl=naive,cases=cases),indent=2))
if any(c['result']=='FAIL' for c in cases):raise SystemExit(1)
