import json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==756
a={'lat':'35.0','lon':'-100.0','start':'20200229','end':'20200301','parameters':'T2M'}
r=e.run('nasa_power.daily_point',a,'execute');assert r['status']=='EXECUTED',r
p=r['result']['records'];assert p['source_scope']=='NASA_POWER_GRIDDED_ESTIMATES_MAY_BE_REVISED_NOT_STATION_OR_LIVE_DATA'
assert set(p['values']['T2M'])=={'20200229','20200301'} and p['coordinates']==[-100,35]
invalid=[{**a,'start':'19801231','end':'19810101'},{**a,'start':'20210229','end':'20210301'},{**a,'start':'20200101','end':'20200301'}]
for b in invalid:
 x=e.run('nasa_power.daily_point',b,'execute');assert x['status']=='REFUSED' and not x['attempted']
pathlib.Path('NASA_SCOPE_W9_PY.json').write_text(json.dumps({'arguments':a,'result':r['result'],'invalid':invalid},indent=2))
print('Historical leap-day range with exact coordinates and explicit gridded source scope; three pre-call refusals')
