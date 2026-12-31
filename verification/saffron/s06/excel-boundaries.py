import json,sys,hashlib
from pathlib import Path
from calendar_ops import checked_excel
cases=[]
def check(id,serials,system,expected,fictitious):
 actual=checked_excel(dict(serials=serials,system=system))
 exp=dict(dates=expected,fictitious=fictitious)
 cases.append(dict(id=id,serials=serials,system=system,expected=exp,actual=actual,pass_=actual==exp))
check('fractional-fictional-day',[59.25,59.999999,60.25,60.5,60.75,60.999999,61.25],1900,['1900-02-28T06:00:00.000','1900-02-28T23:59:59.914',None,None,None,None,'1900-03-01T06:00:00.000'],[2,3,4,5])
check('rounding-carry',[59+86399999.6/86400000,60+86399999.6/86400000],1900,[None,'1900-03-01T00:00:00.000'],[0])
check('1904-leap-fraction',[59.5,60.5],1904,['1904-02-29T12:00:00.000','1904-03-01T12:00:00.000'],[])
check('epoch-crosswalk-1900',[1462.25,25569.75],1900,['1904-01-01T06:00:00.000','1970-01-01T18:00:00.000'],[])
check('epoch-crosswalk-1904',[.25,24107.75],1904,['1904-01-01T06:00:00.000','1970-01-01T18:00:00.000'],[])
for label,v in [('negative-fraction',-0.25),('boolean',True),('exclusive-cap',2900000)]:
 try:checked_excel(dict(serials=[v],system=1900));actual='accepted'
 except ValueError:actual='refused'
 cases.append(dict(id=label,input=v,expected='refused',actual=actual,pass_=actual=='refused'))
assert cases[0]['actual']['dates'][2] is None # incorrect proleptic date must not be reported
print(json.dumps(dict(target_commit='daefae5d82e2f06337748607a132e0c2f0482b16',target_sha256=hashlib.sha256(Path('calendar_ops.py').read_bytes()).hexdigest(),python=sys.version,cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
