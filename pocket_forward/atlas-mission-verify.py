from pathlib import Path
import json,sys,datetime,re,math
P=Path(__file__).parent
sys.path.insert(0,str(P/'execution-bridge'))
from pocket_executor import Executor
import universe_rest as rest
s=json.loads((P/'atlas-mission-candidates.json').read_text())
n=0
for runtime in ('portable','worker'):
 rows=json.loads((P/f'atlas-mission-{runtime}-receipts.json').read_text())
 assert set(x['route'] for x in rows)==set(s)
 for x in rows:
  assert x['status']=='EXECUTED' and x['attempted'] and re.fullmatch('[0-9a-f]{64}',x['result_sha256'])
  assert x['result']['source_url'].startswith(s[x['route']]['origin']+'/')
  assert 0<x['result']['returned_count']<=20
  r=x['result']['records']
  if x['route']=='usno.moon_phases':
   assert len(r)==4 and r[0]=={'phase':'Last Quarter','year':2026,'month':12,'day':30,'time':'18:59'}
   for v in r:
    assert v['phase'] in ('New Moon','First Quarter','Full Moon','Last Quarter')
    datetime.datetime.fromisoformat(f"{v['year']:04}-{v['month']:02}-{v['day']:02}T{v['time']}")
  elif x['route']=='noaa_swpc.solar_xray_6h':
   assert len(r)==8
   for v in r:
    datetime.datetime.fromisoformat(v['time_tag'].replace('Z','+00:00'))
    assert type(v['satellite']) is int and math.isfinite(v['flux']) and v['flux']>=0 and v['energy'] in ('0.05-0.4nm','0.1-0.8nm')
  else:
   assert len(r)==1 and r[0]['icaoId']=='KORD' and r[0]['iataId']=='ORD' and r[0]['country']=='US'
  n+=1
e=Executor()
for route,args in [(r,v['sample']) for r,v in s.items()]:
 assert e.run(route,args,'plan')['status']=='READY_TO_TEST';n+=1
 for bad in ({**args,'token':'fake'},{**args,'url':'https://evil.example'}):
  assert e.run(route,bad,'execute')['status']=='REFUSED';n+=1
 for bad in ([None],{'limit':21},{'limit':True},{'icao':'KORD,KJFK'},{'date':'2026-99-00'}):
  assert e.run(route,bad,'plan')['status']=='REFUSED';n+=1
print('Atlas live receipt verification, typed witness and exact input controls:',n,'PASS')
