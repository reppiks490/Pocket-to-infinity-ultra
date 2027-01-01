from pocket_executor import Executor
from nasa_power_projection import project,UNITS
import json,pathlib
e=Executor();assert len(e.routes)==751
a={'lat':'47.6062','lon':'-122.3321','start':'20200101','end':'20200103','parameters':'PRECTOTCORR,WS10M'}
r=e.run('nasa_power.daily_point',a,'execute');assert r['status']=='EXECUTED',r
assert r['result']['records']['parameters']=={'PRECTOTCORR':'mm/day','WS10M':'m/s'}
b={'lat':0,'lon':0,'start':'20200101','end':'20200101','parameters':['T2M']}
d={'geometry':{'type':'Point','coordinates':[0,0]},'header':{'start':'20200101','end':'20200101','time_standard':'UTC','fill_value':-999},'properties':{'parameter':{'T2M':{'20200101':25}}},'parameters':{'T2M':{'units':'C'}}}
assert project(b,d)['valid_observations']['T2M']==1
for unit in ('F','',None,'m/s'):
 d['parameters']['T2M']['units']=unit
 try:project(b,d)
 except ValueError:pass
 else:raise AssertionError('wrong units passed')
pathlib.Path('NASA_UNITS_W8_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('Exact observed precipitation and wind units; four wrong unit fixtures rejected')
