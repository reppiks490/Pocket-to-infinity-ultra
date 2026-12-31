import json,sys,hashlib
from pathlib import Path
from zoneinfo import TZPATH
from planning_ops import timezones
zones=['UTC','Australia/Sydney','Europe/London','Europe/Paris','Asia/Kolkata']
zonefiles={z:next(Path(p)/z for p in TZPATH if (Path(p)/z).is_file()) for z in zones}
versions={next(Path(p)/'tzdata.zi' for p in TZPATH if (Path(p)/z).is_file() and (Path(p)/'tzdata.zi').is_file()).read_text().splitlines()[0] for z in zones}
assert versions=={'# version 2026c'},versions
cases=[]
def check(id,local,src,dest,fold,expected):
 q=dict(local=local,source_zone=src,target_zone=dest)
 if fold is not None:q['fold']=fold
 try:
  r=timezones(q);actual={k:r[k] for k in ('source','source_fold','utc','target','target_fold','ambiguous_source')}
 except ValueError:actual='refused'
 cases.append(dict(id=id,args=q,expected=expected,actual=actual,pass_=actual==expected))
def out(s,f,u,t,tf,amb):return dict(source=s,source_fold=f,utc=u,target=t,target_fold=tf,ambiguous_source=amb)
L='2024-04-07T02:30:00'
check('sydney-fold-0',L,'Australia/Sydney','UTC',0,out(L+'+11:00',0,'2024-04-06T15:30:00+00:00','2024-04-06T15:30:00+00:00',0,True))
check('sydney-fold-1',L,'Australia/Sydney','UTC',1,out(L+'+10:00',1,'2024-04-06T16:30:00+00:00','2024-04-06T16:30:00+00:00',0,True))
check('sydney-ambiguous-unspecified',L,'Australia/Sydney','UTC',None,'refused')
for f in [0,1,None]:check('sydney-spring-gap-'+str(f),'2024-10-06T02:30:00','Australia/Sydney','UTC',f,'refused')
L='2024-10-27T01:30:00'
check('london-to-paris-fold-0',L,'Europe/London','Europe/Paris',0,out(L+'+01:00',0,'2024-10-27T00:30:00+00:00','2024-10-27T02:30:00+02:00',0,True))
check('london-to-paris-fold-1',L,'Europe/London','Europe/Paris',1,out(L+'+00:00',1,'2024-10-27T01:30:00+00:00','2024-10-27T02:30:00+01:00',1,True))
check('half-hour-source-cross-midnight','2024-07-01T00:15:00','Asia/Kolkata','Australia/Sydney',None,out('2024-07-01T00:15:00+05:30',0,'2024-06-30T18:45:00+00:00','2024-07-01T04:45:00+10:00',0,False))
check('utc-boundary-underflow','1970-01-01T00:00:00','Asia/Kolkata','UTC',None,'refused')
assert cases[0]['actual']['utc']!=cases[1]['actual']['utc'] # wrong fixed offset collapses repeated wall time
print(json.dumps(dict(target_commit='b5a2ec877391b710e84a3487b6f91e3673b2d107',target_sha256=hashlib.sha256(Path('planning_ops.py').read_bytes()).hexdigest(),python=sys.version,iana_version=next(iter(versions)),zone_hashes={z:hashlib.sha256(p.read_bytes()).hexdigest() for z,p in zonefiles.items()},scope='actual isolated conversion using installed IANA data, not native registration, calendar access, or future zone certainty',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
